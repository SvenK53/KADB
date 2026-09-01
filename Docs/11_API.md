# 11 API-Spezifikation (MVP)

## Basis

- Basis-URL: `/api/v1`
- Format: JSON
- Authentifizierung: `X-API-Key`
- Der API-Key wird nicht im Klartext in der Datenbank gespeichert. Die aktuelle Oberfläche enthält noch keine Token-Verwaltung; Tokens müssen bis zur Ergänzung dieser Oberfläche kontrolliert per Migration/Administrationsskript erzeugt werden.

## Health

`GET /api/v1/health`

Antwort:

```json
{"status": "ok", "service": "KADB"}
```

## Aufträge

`GET /api/v1/auftraege`

Header:

```text
X-API-Key: <geheimer-api-key>
```

Die Antwort enthält `id`, `auftragsnummer`, `bezeichnung`, `status`, `kundennummer` und `kunde`. Ohne gültigen Schlüssel wird HTTP 401 zurückgegeben.

## Mobile Zeiterfassung

`GET /api/v1/zeiten` liefert die Zeiteinträge des dem API-Benutzer zugeordneten Mitarbeiters.

`POST /api/v1/zeiten` legt einen Eintrag im Status `eingereicht` an. Beispiel:

```json
{
  "auftrag_id": 1,
  "datum": "2026-09-01",
  "start_zeit": "2026-09-01T08:00",
  "ende_zeit": "2026-09-01T16:30",
  "pause_minuten": 30,
  "kilometer": 12.5,
  "tage": 0,
  "beschreibung": "Inbetriebnahme"
}
```

Ein API-Benutzer muss einem aktiven Mitarbeiter zugeordnet sein. Der API-Key wird in der Administration erzeugt beziehungsweise rotiert und nur bei der Erzeugung angezeigt.
