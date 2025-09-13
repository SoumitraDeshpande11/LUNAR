module.exports = {
  apps: [
    {
      name: 'ai-bridge-server',
      script: 'python',
      args: 'ai_bridge_server.py',
      cwd: './',
      interpreter: 'none',
      env: {
        NODE_ENV: 'development'
      },
      env_production: {
        NODE_ENV: 'production'
      },
      restart_delay: 5000,
      max_restarts: 10,
      min_uptime: '10s'
    },
    {
      name: 'spacecraft-frontend',
      script: 'npm',
      args: 'run dev',
      cwd: './',
      interpreter: 'none',
      env: {
        NODE_ENV: 'development',
        PORT: 3000
      },
      env_production: {
        NODE_ENV: 'production',
        PORT: 3000
      },
      restart_delay: 3000,
      max_restarts: 10,
      min_uptime: '10s'
    }
  ]
};
