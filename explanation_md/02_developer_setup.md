# AlgBlogs — Developer Setup Guide

## Prerequisites (install once)

1. **VS Code** — https://code.visualstudio.com/
2. **Docker Desktop** — https://www.docker.com/products/docker-desktop/
3. **VS Code extension**: "Dev Containers" (`ms-vscode-remote.remote-containers`)
4. **Git** 

That's it. No WSL setup. No Node or Python on your machine. No MongoDB install.

---

## First-Time Setup (takes ~5 min)

```bash
# 1. Clone the repo
git clone https://github.com/imadbenmadi/AlgBlogs.git
cd AlgBlogs

# 2. Open in VS Code
code .
```

VS Code will detect `.devcontainer/` and show a notification:

> **"Folder contains a Dev Container configuration. Reopen in Container?"**
or cntr + shift + p and type `reopen in container`

![alt text](image.png)

Click **"Reopen in Container"**. Docker Desktop builds the Ubuntu container with Node.js 20, Python 3.11, nginx, MongoDB tools, and AWS CLI.

First build takes ~3-5 minutes. Subsequent opens are instant.

---

## Inside the Container

The `setup.sh` script runs automatically and:

- Installs Python dependencies (`pip install -r api/requirements.txt`)
- Runs `npm ci` for `users_ui/` and `admin_dashboard/`
- Creates `.env` from `.dev.env.example`
- Starts nginx (proxies `localhost:4200` → users_ui, `localhost:4201` → admin)
- Adds aliases to `~/.bashrc`

You'll see this when it's ready:

```
╔══════════════════════════════════════════════════════╗
║   Setup complete! Open a new terminal and run:       ║
║                                                      ║
║   devBackend    → FastAPI    → http://localhost:8000 ║
║   devFrontend   → Users UI  → http://localhost:4200  ║
║   devAdmin      → Admin UI  → http://localhost:4201  ║
╚══════════════════════════════════════════════════════╝
```

---

## Daily Development Commands

Open a VS Code terminal (inside the container). You have 3 aliases:

### Start everything

Open **3 terminals** and run one command each:

```bash
# Terminal 1 — FastAPI backend (hot reload)
devBackend
```

```bash
# Terminal 2 — Users UI (hot reload, Next.js)
devFrontend
```

```bash
# Terminal 3 — Admin dashboard (hot reload)
devAdmin
```

| URL                        | Service                                |
| -------------------------- | -------------------------------------- |
| http://localhost:4200      | Users UI (nginx proxy → :3000)         |
| http://localhost:4201      | Admin Dashboard (nginx proxy → :3001)  |
| http://localhost:8000      | FastAPI                                |
| http://localhost:8000/docs | Swagger / OpenAPI                      |
| localhost:27017            | MongoDB (connect from MongoDB Compass) |

### Check everything is running

```bash
algStatus
```

---

## Database — MongoDB

MongoDB runs as a Docker service inside the dev container.

### Connect from MongoDB Compass (on Windows)

```
mongodb://localhost:27017
```

### Restore from a backup file

```bash
# Restore from a .gz archive (the file can be on your Windows drive)
reloadAlgBlogs /c/DBBACKUP/algblogs.20260601.mongo.gz
```

On Windows, `C:\` is mounted as `/c/` inside the container.

The command drops the existing `algblogs` database and restores from the archive. It asks for confirmation first.

### Take a quick local backup

```bash
docker exec $(docker ps --filter name=mongo --format {{.ID}}) \
  mongodump --db algblogs --archive --gzip > /c/DBBACKUP/algblogs.$(date +%Y%m%d).mongo.gz
```

---

## Environment Files

```bash
# Switch to dev environment (default, auto-set on container start)
useDevEnv     # copies .dev.env.example → .env

# Switch to prod environment (for testing prod config locally)
useProdEnv    # copies .prod.env.example → .env (you must fill in secrets first)
```

**Never commit `.env`** — it is in `.gitignore`.  
Only commit `.dev.env.example` and `.prod.env.example` (no real secrets, just templates).

---

## Git Workflow

### Starting a new feature

```bash
# Always branch from staging, not main
git checkout staging
git pull
git checkout -b feature/my-feature-name
```

### When ready to merge

1. Push your branch:
    ```bash
    git push -u origin feature/my-feature-name
    ```
2. Open a Pull Request into `staging` on GitHub
3. CI runs automatically (API smoke test + Next.js builds)
4. Get at least 1 review
5. Merge — staging deploys automatically

### Moving to production

Open a Pull Request from `staging` → `main`.  
CI runs again. Merge — prod deploys automatically.

> **You cannot push directly to `main` or `staging`.** Branch protection enforces PRs.

---

## nginx Port Mapping

The dev container runs nginx to mirror the production/company setup:

```
localhost:4200  →  users_ui Next.js (port 3000)
localhost:4201  →  admin_dashboard Next.js (port 3001)
localhost:8000  →  FastAPI (direct, no proxy)
```

To reload nginx after config changes:

```bash
reloadNginx
```

---

## Troubleshooting

### Container won't start

- Make sure Docker Desktop is running
- Try: `Dev Containers: Rebuild Container` from VS Code Command Palette

### npm install fails

```bash
cd /workspace/users_ui && npm ci
cd /workspace/admin_dashboard && npm ci
```

### MongoDB not reachable

```bash
# Check MongoDB container
docker ps | grep mongo
# Reconnect
mongosh --host localhost:27017
```

### API fails to start

```bash
# Check requirements installed
pip install -r /workspace/api/requirements.txt
# Check .env exists
cat /workspace/.env
```
