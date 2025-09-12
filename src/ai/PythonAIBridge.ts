import * as THREE from 'three';
import { createLogger } from '../utils/logger';

interface AIBridgeState {
    position: [number, number, number];
    velocity: [number, number, number];
    distance: number;
    fuel: number;
    connected: boolean;
    timestamp: number;
}

interface AIResponse {
    thrust: [number, number, number];
    status: string;
    docked: boolean;
    mission_complete: boolean;
    debug?: {
        distance: number;
        speed: number;
        connected: boolean;
        fuel: number;
        nn_thrust: [number, number, number];
        physics_thrust: [number, number, number];
        criteria: {
            distance_ok: boolean;
            speed_ok: boolean;
            connected: boolean;
        };
    };
}

export class PythonAIBridge {
    private log = createLogger('ai:PythonBridge');
    private ws: WebSocket | null = null;
    private isConnected: boolean = false;
    private isConnecting: boolean = false;
    private reconnectTimeout: number | null = null;
    private reconnectAttempts: number = 0;
    private maxReconnectAttempts: number = 5;
    private url: string;
    private lastResponse: AIResponse | null = null;
    private pendingRequests: Map<number, {
        resolve: (response: AIResponse) => void;
        reject: (error: Error) => void;
        timestamp: number;
    }> = new Map();
    private requestId: number = 0;
    private requestTimeout: number = 500; // 500ms timeout for AI responses

    constructor(url: string = 'ws://localhost:5001') {
        this.url = url;
    }

    public async connect(): Promise<void> {
        if (this.isConnected || this.isConnecting) {
            return;
        }

        return new Promise((resolve, reject) => {
            this.log.info(`🔗 Connecting to Python AI Bridge at ${this.url}`);
            this.isConnecting = true;

            try {
                this.ws = new WebSocket(this.url);

                this.ws.onopen = () => {
                    this.log.info('✅ Connected to Python AI Bridge');
                    this.isConnected = true;
                    this.isConnecting = false;
                    this.reconnectAttempts = 0;
                    
                    // Send ping to verify AI is ready
                    this.sendPing();
                    resolve();
                };

                this.ws.onmessage = (event) => {
                    try {
                        const data = JSON.parse(event.data);
                        this.handleMessage(data);
                    } catch (error) {
                        this.log.error('Failed to parse message from AI bridge:', error);
                    }
                };

                this.ws.onclose = (event) => {
                    this.log.warn(`🔌 Disconnected from AI bridge: ${event.code} - ${event.reason}`);
                    this.isConnected = false;
                    this.isConnecting = false;
                    this.ws = null;

                    // Reject any pending requests
                    for (const [id, request] of this.pendingRequests.entries()) {
                        request.reject(new Error('Connection closed'));
                        this.pendingRequests.delete(id);
                    }

                    // Schedule reconnection if not at max attempts
                    if (this.reconnectAttempts < this.maxReconnectAttempts) {
                        this.scheduleReconnect();
                    } else {
                        this.log.error('❌ Max reconnection attempts reached');
                    }
                };

                this.ws.onerror = (error) => {
                    this.log.error('❌ WebSocket error:', error);
                    this.isConnecting = false;
                    reject(new Error('Failed to connect to AI bridge'));
                };

                // Connection timeout
                setTimeout(() => {
                    if (this.isConnecting) {
                        this.log.error('❌ Connection timeout');
                        this.isConnecting = false;
                        if (this.ws) {
                            this.ws.close();
                        }
                        reject(new Error('Connection timeout'));
                    }
                }, 5000);

            } catch (error) {
                this.isConnecting = false;
                reject(error);
            }
        });
    }

    private scheduleReconnect(): void {
        if (this.reconnectTimeout) {
            return;
        }

        this.reconnectAttempts++;
        const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts - 1), 10000);
        
        this.log.info(`🔄 Scheduling reconnection attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts} in ${delay}ms`);
        
        this.reconnectTimeout = window.setTimeout(() => {
            this.reconnectTimeout = null;
            this.connect().catch((error) => {
                this.log.error('Reconnection failed:', error);
            });
        }, delay);
    }

    private handleMessage(data: any): void {
        switch (data.type) {
            case 'control_command':
                // Handle AI response
                if (data.command) {
                    this.lastResponse = data.command;
                    
                    // Resolve any pending request
                    for (const [id, request] of this.pendingRequests.entries()) {
                        request.resolve(data.command);
                        this.pendingRequests.delete(id);
                        break; // Only resolve the first pending request
                    }
                }
                break;

            case 'pong':
                this.log.debug('📡 AI bridge health check: OK');
                break;

            case 'reset_ack':
                this.log.info('🔄 AI state reset acknowledged');
                break;

            default:
                this.log.debug('Received unknown message type:', data.type);
        }
    }

    private sendPing(): void {
        if (!this.isConnected || !this.ws) return;

        const message = {
            type: 'ping',
            timestamp: Date.now()
        };

        try {
            this.ws.send(JSON.stringify(message));
        } catch (error) {
            this.log.error('Failed to send ping:', error);
        }
    }

    public async getControlCommand(state: AIBridgeState): Promise<AIResponse> {
        if (!this.isConnected || !this.ws) {
            throw new Error('AI bridge not connected');
        }

        return new Promise((resolve, reject) => {
            const id = ++this.requestId;
            const timeout = setTimeout(() => {
                this.pendingRequests.delete(id);
                reject(new Error('AI response timeout'));
            }, this.requestTimeout);

            // Store request for response matching
            this.pendingRequests.set(id, {
                resolve: (response) => {
                    clearTimeout(timeout);
                    resolve(response);
                },
                reject: (error) => {
                    clearTimeout(timeout);
                    reject(error);
                },
                timestamp: Date.now()
            });

            const message = {
                type: 'state_update',
                state,
                id,
                timestamp: Date.now()
            };

            try {
                this.ws!.send(JSON.stringify(message));
            } catch (error) {
                this.pendingRequests.delete(id);
                clearTimeout(timeout);
                reject(error);
            }
        });
    }

    public async resetAI(): Promise<void> {
        if (!this.isConnected || !this.ws) {
            throw new Error('AI bridge not connected');
        }

        const message = {
            type: 'reset',
            timestamp: Date.now()
        };

        try {
            this.ws.send(JSON.stringify(message));
        } catch (error) {
            this.log.error('Failed to send reset command:', error);
            throw error;
        }
    }

    public getConnectionStatus(): {
        connected: boolean;
        connecting: boolean;
        lastResponse: AIResponse | null;
        reconnectAttempts: number;
    } {
        return {
            connected: this.isConnected,
            connecting: this.isConnecting,
            lastResponse: this.lastResponse,
            reconnectAttempts: this.reconnectAttempts
        };
    }

    public disconnect(): void {
        this.log.info('🔌 Disconnecting from AI bridge');
        
        if (this.reconnectTimeout) {
            clearTimeout(this.reconnectTimeout);
            this.reconnectTimeout = null;
        }

        this.reconnectAttempts = this.maxReconnectAttempts; // Prevent reconnection

        if (this.ws) {
            this.ws.close(1000, 'Intentional disconnect');
            this.ws = null;
        }

        this.isConnected = false;
        this.isConnecting = false;

        // Clear pending requests
        for (const [id, request] of this.pendingRequests.entries()) {
            request.reject(new Error('Disconnected'));
            this.pendingRequests.delete(id);
        }
    }

    // Helper method to convert Three.js vectors to array format
    public static vectorToArray(vector: THREE.Vector3): [number, number, number] {
        return [vector.x, vector.y, vector.z];
    }
}
