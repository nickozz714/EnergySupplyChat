#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if ! node --version 2>/dev/null | grep -qE '^v(2[0-9]|[3-9][0-9])\.'; then
  curl -fsSL https://deb.nodesource.com/setup_20.x | bash - > /dev/null 2>&1
  apt-get install -y -qq nodejs > /dev/null 2>&1 || true
fi
pip install -q -r backend/requirements.txt

# Twee mogelijke omgevingen voor de database:
#
# 1. LabX (of een andere omgeving die de database al kant-en-klaar meegeeft):
#    herkenbaar aan LabX-eigen env-variabelen (LABX_*) en/of al vooraf gezette
#    MYSQL_*-variabelen. Daar draait één gedeelde mysql-dienst voor alle
#    branch-labs tegelijk (met echte data) — die gebruiken we as-is en we
#    genereren of roteren er NOOIT een wachtwoord voor.
# 2. Een lokale checkout buiten LabX: geen van die variabelen is gezet, en er
#    is dus ook geen gedeelde database. Die zetten we zelf op als eigen,
#    private container (docker-compose.local.yml) met een zelf gegenereerde
#    gebruikersnaam/wachtwoord — veilig, want die database deelt niemand anders.
if [ -n "${LABX_LAB_URL:-}" ] || [ -n "${LABX_BRANCH:-}" ] || [ -n "${MYSQL_HOST:-}${MYSQL_USER:-}${MYSQL_PASSWORD:-}" ]; then
  echo "Omgeving met kant-en-klare database gedetecteerd (LabX en/of vooraf gezette MYSQL_*-variabelen)."
  echo "Gebruik die configuratie as-is; er wordt geen wachtwoord gegenereerd of gewijzigd."
  export MYSQL_HOST="${MYSQL_HOST:-mysql}"
  export MYSQL_PORT="${MYSQL_PORT:-3306}"
  export MYSQL_USER="${MYSQL_USER:-app}"
  export MYSQL_PASSWORD="${MYSQL_PASSWORD:-app_wachtwoord}"
  export MYSQL_DATABASE="${MYSQL_DATABASE:-energysupplychat}"
  export MYSQL_READONLY_USER="${MYSQL_READONLY_USER:-$MYSQL_USER}"
  export MYSQL_READONLY_PASSWORD="${MYSQL_READONLY_PASSWORD:-$MYSQL_PASSWORD}"
else
  if [ -f .env ]; then
    echo "Lokale .env gevonden: hergebruik de bestaande (eigen) database-configuratie."
    set -a
    source .env
    set +a
  else
    echo "Lokale ontwikkelomgeving zonder .env: zet een eigen, private database op via docker-compose.local.yml..."
    if ! command -v docker >/dev/null 2>&1; then
      echo "Docker is nodig om lokaal een database op te zetten (zie docker-compose.local.yml)." >&2
      echo "Installeer Docker, of vul zelf .env in (zie .env.example) met je eigen database." >&2
      exit 1
    fi

    export MYSQL_HOST=127.0.0.1
    export MYSQL_PORT=3306
    export MYSQL_USER=app
    export MYSQL_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_hex(16))')"
    export MYSQL_DATABASE=energysupplychat
    export MYSQL_READONLY_USER="$MYSQL_USER"
    export MYSQL_READONLY_PASSWORD="$MYSQL_PASSWORD"

    cat > .env <<ENVEOF
# Automatisch gegenereerd door start.sh: eigen, private lokale database (buiten
# LabX), opgezet via docker-compose.local.yml. Zie .env.example voor uitleg.
MYSQL_HOST=$MYSQL_HOST
MYSQL_PORT=$MYSQL_PORT
MYSQL_USER=$MYSQL_USER
MYSQL_PASSWORD=$MYSQL_PASSWORD
MYSQL_DATABASE=$MYSQL_DATABASE
MYSQL_READONLY_USER=$MYSQL_READONLY_USER
MYSQL_READONLY_PASSWORD=$MYSQL_READONLY_PASSWORD
ANTHROPIC_API_KEY=
ANTHROPIC_MODEL=
ENVEOF
    echo ".env aangemaakt met een nieuw gegenereerd database-wachtwoord."
  fi

  docker compose -f docker-compose.local.yml up -d

  echo "Wachten tot de lokale database klaar is..."
  for i in $(seq 1 30); do
    if python3 -c "
import pymysql, sys
try:
    pymysql.connect(host='$MYSQL_HOST', port=$MYSQL_PORT, user='$MYSQL_USER', password='$MYSQL_PASSWORD', database='$MYSQL_DATABASE', connect_timeout=2).close()
except Exception:
    sys.exit(1)
"; then
      break
    fi
    sleep 2
  done
fi

echo "Database aanmaken/seeden indien nodig..."
(cd backend && python scripts/seed_data.py)
(cd backend && python scripts/seed_metadata.py)

(cd frontend && npm install --silent)
(cd backend && uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload) &
(cd backend && python -m app.mcp.server) &
(cd frontend && npm run dev -- --host 0.0.0.0 --port 5173) &
wait
