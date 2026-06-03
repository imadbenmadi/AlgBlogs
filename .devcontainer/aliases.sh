#!/bin/bash
# AlgBlogs developer aliases
# Auto-sourced from ~/.bashrc inside the dev container.
# DO NOT run this directly — it defines functions and aliases.

export ALGBLOGS_ROOT=/workspace

# ── Start users UI (Next.js, hot reload, port 3000 → nginx :4200) ─────────────
alias devFrontend='cd $ALGBLOGS_ROOT/users_ui && npm install --silent && npm run dev'

# ── Start admin dashboard (Next.js, hot reload, port 3001 → nginx :4201) ──────
alias devAdmin='cd $ALGBLOGS_ROOT/admin_dashboard && npm install --silent && npm run dev'

# ── Start FastAPI backend (hot reload, port 8000) ─────────────────────────────
alias devBackend='cd $ALGBLOGS_ROOT/api && pip install -r requirements.txt -q && \
    uvicorn main:app --reload --host 0.0.0.0 --port 8000'

# ── Restore MongoDB from a .gz archive backup ─────────────────────────────────
# Usage:  reloadAlgBlogs /c/DBBACKUP/algblogs.20260601.mongo.gz
# On Windows the C:\ drive is mounted at /c/ inside the container.
reloadAlgBlogs() {
    if [ -z "$1" ]; then
        echo "Usage: reloadAlgBlogs /path/to/backup.gz"
        echo "Example: reloadAlgBlogs /c/DBBACKUP/algblogs.20260601.mongo.gz"
        return 1
    fi
    echo "⚠  This will DROP and restore the 'algblogs' database."
    printf "Continue? [y/N] "
    read -r confirm
    if [ "$confirm" != "y" ] && [ "$confirm" != "Y" ]; then
        echo "Cancelled."
        return 0
    fi
    echo "→ Restoring from: $1"
    mongorestore \
        --host "${MONGO_HOST:-localhost}:27017" \
        --gzip \
        --archive="$1" \
        --drop \
        --nsInclude="algblogs.*"
    echo "✓ Restore complete. Verify: mongosh --host ${MONGO_HOST:-localhost} algblogs --eval 'db.stats()'"
}

# ── Switch between dev and prod environment files ─────────────────────────────
alias useDevEnv='cp $ALGBLOGS_ROOT/.dev.env.example $ALGBLOGS_ROOT/.env && echo "→ Switched to DEV env"'
alias useProdEnv='cp $ALGBLOGS_ROOT/.prod.env.example $ALGBLOGS_ROOT/.env && echo "→ Switched to PROD env (fill in secrets!)"'

# ── Reload nginx proxy ────────────────────────────────────────────────────────
alias reloadNginx='sudo nginx -s reload && echo "→ nginx reloaded"'

# ── Quick health check ────────────────────────────────────────────────────────
algStatus() {
    echo "=== AlgBlogs Service Status ==="
    echo -n "API (port 8000):   "
    curl -sf http://localhost:8000/health && echo " ✓ OK" || echo " ✗ DOWN"
    echo -n "Users UI (4200):   "
    curl -sf -o /dev/null http://localhost:4200 && echo " ✓ OK" || echo " ✗ DOWN (run devFrontend)"
    echo -n "Admin UI (4201):   "
    curl -sf -o /dev/null http://localhost:4201 && echo " ✓ OK" || echo " ✗ DOWN (run devAdmin)"
    echo -n "MongoDB (27017):   "
    mongosh --host "${MONGO_HOST:-localhost}:27017" --eval "db.adminCommand('ping')" --quiet \
        && echo " ✓ OK" || echo " ✗ DOWN"
}
