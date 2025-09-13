# Multi-stage build for spacecraft autopilot system
FROM node:22-alpine AS frontend-build

# Set working directory
WORKDIR /app

# Copy package files
COPY package*.json ./
COPY tsconfig*.json ./
COPY vite.config.ts ./
COPY tailwind.config.js ./
COPY postcss.config.js ./

# Install dependencies
RUN npm install --legacy-peer-deps

# Copy source code
COPY src/ ./src/
COPY public/ ./public/
COPY index.html ./

# Build the application
RUN npm run build

# Production stage with Python and Node
FROM python:3.11-slim

# Install Node.js
RUN curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
    && apt-get install -y nodejs

# Set working directory
WORKDIR /app

# Copy Python requirements and install
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy AI server files
COPY ai_bridge_server.py ./
COPY ai_bridge_server_trained.py ./
COPY ai_bridge_server_absolute_zero.py ./
COPY ai_bridge_server_zero_distance.py ./

# Copy built frontend from previous stage
COPY --from=frontend-build /app/dist ./dist

# Install serve to serve static files
RUN npm install -g serve

# Create startup script
COPY docker-start.sh ./
RUN chmod +x docker-start.sh

# Expose ports
EXPOSE 3000 8765

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:3000/ || exit 1

# Start both services
CMD ["./docker-start.sh"]
