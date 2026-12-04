#!/usr/bin/env bash
# Run Ad Director on your own machine: ./run-local.sh   (then open http://localhost:8000)
set -euo pipefail
cd "$(dirname "$0")"

command -v python3 >/dev/null || { echo "Install Python 3.10+ first."; exit 1; }
if [ ! -d .venv ]; then
  echo "First run: creating .venv and installing dependencies..."
  python3 -m venv .venv
  .venv/bin/pip install -q --upgrade pip
  .venv/bin/pip install -q -r requirements.txt
fi

.venv/bin/python scripts/doctor.py || true

if [ -n "${ANTHROPIC_API_KEY:-}" ]; then
  echo "Live runs: using ANTHROPIC_API_KEY."
elif command -v claude >/dev/null; then
  echo "Live runs: using your Claude Code login (run 'claude' once and /login if you haven't)."
  export AD_DIRECTOR_USE_CLAUDE_LOGIN=1
else
  echo "No ANTHROPIC_API_KEY and no Claude Code installed: demo runs only."
fi

PORT="${PORT:-8000}"
echo
echo "  Ad Director → http://localhost:$PORT   (Ctrl+C to stop)"
echo
( sleep 2; (open "http://localhost:$PORT" || xdg-open "http://localhost:$PORT") >/dev/null 2>&1 || true ) &
exec .venv/bin/uvicorn app.server:app --host 127.0.0.1 --port "$PORT"
