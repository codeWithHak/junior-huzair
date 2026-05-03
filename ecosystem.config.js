// PM2 Process Manager Configuration for Junior Huzair
// Start all services: pm2 start ecosystem.config.js
// Monitor: pm2 monit
// Logs: pm2 logs

module.exports = {
  apps: [
    {
      name: "orchestrator",
      script: "uv",
      args: "run python -m src.junior_huzair.orchestrator",
      cwd: "./",
      restart_delay: 5000,
      max_restarts: 10,
      autorestart: true,
      watch: false,
      env: {
        PYTHONUNBUFFERED: "1",
      },
    },
    {
      name: "fs-watcher",
      script: "uv",
      args: "run python watchers/filesystem_watcher.py",
      cwd: "./",
      restart_delay: 3000,
      max_restarts: 10,
      autorestart: true,
      watch: false,
      env: {
        PYTHONUNBUFFERED: "1",
      },
    },
    {
      name: "gmail-watcher",
      script: "uv",
      args: "run python watchers/gmail_watcher.py",
      cwd: "./",
      restart_delay: 10000,
      max_restarts: 5,
      autorestart: true,
      watch: false,
      env: {
        PYTHONUNBUFFERED: "1",
      },
    },
    // Uncomment when WhatsApp session is configured:
    // {
    //   name: "whatsapp-watcher",
    //   script: "uv",
    //   args: "run python watchers/whatsapp_watcher.py",
    //   cwd: "./",
    //   restart_delay: 10000,
    //   max_restarts: 5,
    //   autorestart: true,
    //   watch: false,
    // },
  ],
};
