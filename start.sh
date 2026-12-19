#!/usr/bin/env bash
set -e
if ! node --version 2>/dev/null | grep -qE '^v(2[0-9]|[3-9][0-9])\.'; then
  curl -fsSL https://deb.nodesource.com/setup_20.x | bash - > /dev/null 2>&1
  apt-get install -y -qq nodejs > /dev/null 2>&1 || true
fi
pip install -q -r backend/requirements.txt
(cd frontend && npm install --silent)
(cd backend && uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload) &
(cd backend && python -m app.mcp.server) &
(cd frontend && npm run dev -- --host 0.0.0.0 --port 5173) &
wait
