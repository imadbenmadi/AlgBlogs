#!/bin/bash
# AlgBlogs dev container setup script
# Runs once after the container is created (postCreateCommand in devcontainer.json)
set -e

WORKSPACE=/workspace
echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║   AlgBlogs Dev Container — First-time Setup          ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""

# ── Python dependencies ────────────────────────────────────────────────────────
echo "→ [1/4] Installing Python dependencies..."
cd "$WORKSPACE/api"
pip install -r requirements.txt -q
echo "   ✓ Done"

# ── users_ui dependencies ──────────────────────────────────────────────────────
echo "→ [2/4] Installing users_ui dependencies (npm ci)..."
cd "$WORKSPACE/users_ui"
npm ci --silent 2>&1 | tail -3
echo "   ✓ Done"

# ── admin_dashboard dependencies ──────────────────────────────────────────────
echo "→ [3/4] Installing admin_dashboard dependencies (npm ci)..."
cd "$WORKSPACE/admin_dashboard"
npm ci --silent 2>&1 | tail -3
echo "   ✓ Done"

# ── .env setup ─────────────────────────────────────────────────────────────────
if [ ! -f "$WORKSPACE/.env" ]; then
    cp "$WORKSPACE/.dev.env.example" "$WORKSPACE/.env"
    echo "→ Created .env from .dev.env.example"
fi

# ── Load aliases into .bashrc ──────────────────────────────────────────────────
echo "→ [4/4] Configuring shell aliases..."
if ! grep -q "algblogs aliases" ~/.bashrc 2>/dev/null; then
    cat >> ~/.bashrc <<'EOF'

# ── algblogs aliases ──────────────────────────────────────────────────────────
source /workspace/.devcontainer/aliases.sh
EOF
fi
echo "   ✓ Done"

# ── Start nginx proxy ──────────────────────────────────────────────────────────
sudo nginx 2>/dev/null || sudo nginx -s reload
echo "→ nginx started"

echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║   Setup complete! Open a new terminal and run:       ║"
echo "║                                                      ║"
echo "║   devBackend    → FastAPI    → http://localhost:8000 ║"
echo "║   devFrontend   → Users UI  → http://localhost:4200  ║"
echo "║   devAdmin      → Admin UI  → http://localhost:4201  ║"
echo "║                                                      ║"
echo "║   reloadAlgBlogs /c/DBBACKUP/file.gz  (restore DB)   ║"
echo "║   algStatus                           (health check) ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""
