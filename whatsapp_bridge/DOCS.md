# WhatsApp-Brücke (WAHA)

Diese App betreibt [WAHA](https://waha.devlike.pro) (WAHA Core, Apache-2.0) mit der GOWS-Engine ohne Browser und gibt
neue WhatsApp-Nachrichten per Webhook an Home Assistant weiter.

**Wichtig:** WAHA ist ein inoffizieller WhatsApp-Client. Die Nutzung verstößt gegen die Nutzungsbedingungen von WhatsApp;
eine Sperre der Nummer ist möglich.

## Einrichtung

1. In der Konfiguration einen eigenen API-Schlüssel (mind. 16 Zeichen) und ein Dashboard-Passwort (mind. 12 Zeichen)
   eintragen und die App starten.
2. `http://<home-assistant>:3000/dashboard` öffnen, mit `admin` und dem Passwort anmelden, den API-Schlüssel eingeben.
3. Session `default` starten und den QR-Code in WhatsApp unter „Verknüpfte Geräte“ scannen.
