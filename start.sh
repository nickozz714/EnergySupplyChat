#!/usr/bin/env bash
set -e
apt-get update -qq && apt-get install -y -qq nodejs npm > /dev/null 2>&1 || true
pip install -q -r backend/requirements.txt
(cd frontend && npm install --silent)
(cd backend && uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload) &
(cd backend && python -m app.mcp.server) &
(cd frontend && npm run dev -- --host 0.0.0.0 --port 5173) &
wait
