#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if ! node --version 2>/dev/null | grep -qE '^v(2[0-9]|[3-9][0-9])\.'; then
  curl -fsSL https://deb.nodesource.com/setup_20.x | bash - > /dev/null 2>&1
  apt-get install -y -qq nodejs > /dev/null 2>&1 || true
fi
pip install -q -r backend/requirements.txt

# Bij een schone checkout (geen .env) genereren we er een: vaste MySQL-host/poort/database
# (zie backend/app/core/db.py voor de defaults), en een nieuw, willekeurig gegenereerd
# wachtwoord voor de bestaande database-gebruiker. Dat wachtwoord wordt ook direct op de
# database zelf gezet (ALTER USER op de eigen sessie, dus geen CREATE USER/GRANT-rechten
# nodig) zodat .env en de echte database altijd in sync zijn. Staat er al een .env, dan
# laten we die met rust.
if [ ! -f .env ]; then
  echo "Geen .env gevonden: genereer database-wachtwoord en basisconfiguratie..."
  python3 - <<'PYEOF'
import os
import secrets
import pymysql

host = os.environ.get("MYSQL_HOST", "mysql")
port = int(os.environ.get("MYSQL_PORT", "3306"))
user = os.environ.get("MYSQL_USER", "app")
database = os.environ.get("MYSQL_DATABASE", "energysupplychat")
default_password = os.environ.get("MYSQL_PASSWORD", "app_wachtwoord")

new_password = secrets.token_hex(16)
try:
    conn = pymysql.connect(host=host, port=port, user=user, password=default_password, connect_timeout=5)
    with conn.cursor() as cur:
        cur.execute("ALTER USER USER() IDENTIFIED BY %s", (new_password,))
    conn.commit()
    conn.close()
    print(f"Database-wachtwoord voor '{user}' gegenereerd en toegepast.")
except Exception as exc:
    print(f"Kon wachtwoord niet roteren ({exc}); val terug op het bestaande wachtwoord.")
    new_password = default_password

with open(".env", "w") as fh:
    fh.write(
        "# Automatisch gegenereerd door start.sh bij de eerste start.\n"
        "# Zie .env.example voor uitleg per variabele.\n"
        f"MYSQL_HOST={host}\n"
        f"MYSQL_PORT={port}\n"
        f"MYSQL_USER={user}\n"
        f"MYSQL_PASSWORD={new_password}\n"
        f"MYSQL_DATABASE={database}\n"
        f"MYSQL_READONLY_USER={user}\n"
        f"MYSQL_READONLY_PASSWORD={new_password}\n"
        "ANTHROPIC_API_KEY=\n"
        "ANTHROPIC_MODEL=\n"
    )
print(".env aangemaakt.")
PYEOF
fi

set -a
source .env
set +a

echo "Database aanmaken/seeden indien nodig..."
(cd backend && python scripts/seed_data.py)
(cd backend && python scripts/seed_metadata.py)

(cd frontend && npm install --silent)
(cd backend && uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload) &
(cd backend && python -m app.mcp.server) &
(cd frontend && npm run dev -- --host 0.0.0.0 --port 5173) &
wait
