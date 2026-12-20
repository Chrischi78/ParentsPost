#!/bin/sh
set -e

OPTIONS=/data/options.json
option() {
  node -e "const o=require('$OPTIONS'); const v=o['$1']; process.stdout.write(v === undefined || v === null ? '' : String(v))"
}

API_KEY="$(option api_key)"
DASHBOARD_PASSWORD="$(option dashboard_password)"
WEBHOOK_URL="$(option webhook_url)"

if [ "${#API_KEY}" -lt 16 ] || [ "${#DASHBOARD_PASSWORD}" -lt 12 ]; then
  echo "Bitte in der Konfiguration einen API-Schlüssel (mind. 16 Zeichen) und ein Dashboard-Passwort (mind. 12 Zeichen) eintragen." >&2
  exit 1
fi

export WAHA_API_KEY="$API_KEY"
export WAHA_DASHBOARD_ENABLED=True
export WAHA_DASHBOARD_USERNAME=admin
export WAHA_DASHBOARD_PASSWORD="$DASHBOARD_PASSWORD"
export WHATSAPP_SWAGGER_USERNAME=admin
export WHATSAPP_SWAGGER_PASSWORD="$DASHBOARD_PASSWORD"
if [ -n "$WEBHOOK_URL" ]; then
  export WHATSAPP_HOOK_URL="$WEBHOOK_URL"
fi

mkdir -p /data/sessions /data/media
rm -rf /app/.sessions /app/.media
ln -s /data/sessions /app/.sessions
ln -s /data/media /app/.media

echo "WhatsApp-Brücke startet (Engine GOWS). Dashboard: http://<home-assistant>:3000/dashboard"
exec /entrypoint.sh
