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

if [ -n "$WEBHOOK_URL" ]; then
  node -e '
const key = process.env.WAHA_API_KEY;
const hook = process.env.WHATSAPP_HOOK_URL;
const base = "http://127.0.0.1:3000";
async function sync() {
  try {
    const sessions = await (await fetch(base + "/api/sessions", { headers: { "X-Api-Key": key } })).json();
    for (const session of sessions) {
      if (session.status !== "WORKING") continue;
      const raw = await (await fetch(base + "/api/" + encodeURIComponent(session.name) + "/groups?limit=1000", { headers: { "X-Api-Key": key } })).json();
      const items = Array.isArray(raw) ? raw : Object.values(raw || {});
      const groups = items
        .map((g) => ({ id: String(g.JID || (g.id && (g.id._serialized || g.id)) || ""), name: String(g.Name || g.subject || g.name || "") }))
        .filter((g) => g.id.endsWith("@g.us") && g.name);
      await fetch(hook, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ event: "bridge.groups", session: session.name, payload: groups }) });
      console.log("Gruppenliste an Home Assistant gemeldet: " + groups.length + " Gruppen");
    }
  } catch (error) {
    console.log("Gruppenliste konnte nicht gemeldet werden: " + error.message);
  }
}
setTimeout(sync, 90000);
setInterval(sync, 6 * 3600 * 1000);
' &
fi

echo "WhatsApp-Brücke startet (Engine GOWS). Dashboard: http://<home-assistant>:3000/dashboard"
exec /entrypoint.sh
