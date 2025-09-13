# 🚀 Spacecraft Autopilot - Deployment Guide

This guide provides multiple deployment options for your Spacecraft Autopilot system, from simple local development to production containerized deployment.

## 📋 Prerequisites

- **Node.js** 22.x or higher
- **Python** 3.8 or higher
- **Git** (for cloning/updating)

## 🎯 Quick Start Options

### Option 1: One-Click PowerShell Script (Recommended for Windows)

**🆕 SMART AI MANAGEMENT (Recommended):**

```powershell
# Just double-click start-with-api.ps1 or run:
.\start-with-api.ps1
```

✨ **NEW FEATURES:**
- 🤖 **AI server starts automatically** when you click AI simulation buttons
- 📊 **Real-time status indicators** (Green ✅ / Red ❌)
- 🎯 **No manual AI server management** - just click and go!
- 🔧 **Smart error handling** with helpful instructions

**Classic method (always-on AI server):**

```powershell
# Just double-click start.ps1 or run:
.\start.ps1
```

Both scripts will:
- ✅ Check dependencies (Python, Node.js)
- 📦 Create Python virtual environment
- 📦 Install all dependencies automatically
- 🌐 Start Frontend with landing page
- 🎯 Open http://localhost:3000 (Landing page)
- 🚀 Access demo at http://localhost:3000/demo

### Option 2: Batch File (Windows Alternative)

```cmd
# Double-click start.bat or run:
start.bat
```

### Option 3: NPM Scripts (Cross-platform)

```bash
# Install dependencies first (one-time setup)
npm run deploy:setup

# Start both AI server and frontend together
npm run start:full
```

## 🔧 Advanced Options

### PM2 Process Manager (Production-like)

PM2 provides process monitoring, auto-restart, and logging:

```bash
# Install PM2 globally (one-time)
npm install -g pm2

# Start all services with PM2
npm run start:pm2

# Check status
npm run status:pm2

# View logs
npm run logs:pm2

# Stop services
npm run stop:pm2

# Restart services
npm run restart:pm2
```

### Manual Setup (If you want control)

```bash
# Terminal 1: Start AI Server
python ai_bridge_server.py

# Terminal 2: Start Frontend
npm run dev
```

## 🐳 Docker Deployment (Production)

### Local Docker Build

```bash
# Build and run with Docker
docker build -t spacecraft-autopilot .
docker run -p 3000:3000 -p 8765:8765 spacecraft-autopilot
```

### Docker Compose (Recommended)

```bash
# Start with docker-compose
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

## 🌐 Production Deployment Options

### 1. VPS/Cloud Server (DigitalOcean, AWS, etc.)

```bash
# On your server:
git clone <your-repo>
cd spacecraft-autopilot-main

# Option A: Docker (Recommended)
docker-compose up -d

# Option B: PM2
npm run deploy:setup
npm run start:pm2
```

### 2. Heroku Deployment

Create `Procfile`:
```
web: npm run build && serve -s dist -p $PORT
ai: python ai_bridge_server.py
```

### 3. Vercel/Netlify (Frontend only)

For frontend-only deployment, you'll need to modify the AI connection to point to your separately hosted AI server.

## 🔧 Configuration

### Environment Variables

Create `.env` file:

```env
# Frontend
VITE_AI_SERVER_URL=ws://localhost:8765

# Production
VITE_AI_SERVER_URL=wss://your-domain.com:8765
NODE_ENV=production
```

### AI Server Configuration

Edit `ai_bridge_server.py` to change:
- WebSocket port (default: 8765)
- AI model parameters
- Connection settings

## 🎯 Access Your Application

After starting with any method:

- 🏠 **Landing Page**: http://localhost:3000
- 🚀 **Demo**: http://localhost:3000/demo  
- 🤖 **AI Server**: ws://localhost:8765

## 🛠️ Troubleshooting

### Common Issues

1. **Port already in use**
   ```bash
   # Find and kill process using port 3000
   netstat -ano | findstr :3000
   taskkill /PID <PID> /F
   ```

2. **Python/Node not found**
   - Install from official websites
   - Add to PATH environment variable

3. **Permission issues (PowerShell)**
   ```powershell
   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
   ```

4. **Dependencies issues**
   ```bash
   # Clean install
   rm -rf node_modules package-lock.json
   npm install --legacy-peer-deps
   ```

## 📊 Monitoring & Logs

### PM2 Monitoring
```bash
pm2 status          # Process status
pm2 logs            # View logs
pm2 monit           # Real-time monitoring
```

### Docker Logs
```bash
docker-compose logs -f spacecraft-autopilot
```

## 🚀 Production Checklist

- [ ] Set `NODE_ENV=production`
- [ ] Configure proper domain/SSL
- [ ] Set up monitoring (PM2/Docker health checks)
- [ ] Configure firewall (ports 3000, 8765)
- [ ] Set up backup strategy
- [ ] Configure log rotation
- [ ] Test auto-restart on server reboot

## 📝 Scripts Summary

| Command | Description |
|---------|-------------|
| `.\start-with-api.ps1` | 🆕 **Smart AI auto-start** (Windows) |
| `.\start.ps1` | 🎯 One-click start (Windows) |
| `start.bat` | 🎯 One-click start (Windows CMD) |
| `npm run start:with-api` | Smart AI management via API |
| `npm run start:full` | Start both AI & frontend |
| `npm run start:pm2` | Start with PM2 process manager |
| `npm run deploy:setup` | Install all dependencies |
| `docker-compose up` | Start with Docker |

Choose the method that best fits your deployment needs!
