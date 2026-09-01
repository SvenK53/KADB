# 12 Betrieb unter Debian/Linux

## Entwicklungsstart

```bash
cd /pfad/zu/KADB
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export KADB_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
python app.py
```

## Datenbank und Sicherung

Die Entwicklungsdatenbank liegt standardmäßig als `kadb.sqlite3` im Projektverzeichnis. Vor Importen und Änderungen an produktionsnahen Daten ist eine konsistente Sicherung zu erstellen. Für den späteren Mehrbenutzerbetrieb ist PostgreSQL mit getesteter Sicherungs- und Wiederherstellungsstrategie vorzusehen.

## Produktivbetrieb

Der integrierte Flask-Entwicklungsserver ist nicht als produktiver Webserver vorgesehen. Für den Produktivbetrieb sind WSGI-Deployment, Reverse Proxy mit TLS 1.3, Secret-Management, Protokollierung, Monitoring, Backup, Restore-Test und Berechtigungskonzept separat abzunehmen. `KADB_DEBUG=0` muss gesetzt bleiben.
