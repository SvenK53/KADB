# KADB – Kunden- und Auftragsdatenbank

KADB ist eine schlanke Flask-Webanwendung für Kundenstammdaten, Aufträge, Arbeitszeiterfassung, Kostenübersichten, Rechnungen, Reports und Excel-Datenaustausch.

## Funktionsumfang

- responsive Dashboard-, Kunden- und Auftragsverwaltung
- eindeutige Auftragsnummer und verpflichtende Kundenzuordnung
- Netto-Stunden-, Tages- und Kilometersätze sowie Materialwert; Kundensätze werden bei neuen Aufträgen vorbelegt
- manuelle Zeiterfassung und Start/Stop-Timer mit Einsatzort, Abrechnungsart, Reisezeit und Stundenzettel-Option
- sortierte Kunden-, Auftrags- und Zeiterfassungslisten; nicht abgerechnete Zeiteinträge können gelöscht werden
- Genehmigung von Zeiteinträgen durch Projekt-Leitung oder Administration
- Kosten-Roll-up, monatliche Zwischenrechnungen und Schlussrechnung mit eingefrorenem Steuersatz
- PDF-Rechnung (wenn WeasyPrint installiert) und XML-Export
- Firmenlogo und abgestimmtes Blau-/Weiß-Design
- CSV-/Excel-Reports sowie Excel-Import/-Export aller freigegebenen Tabellen
- editierbarer Stundenzettel mit PDF-Ausgabe nach der Vorlage `leer_AZN.pdf`
- Rollen: Admin, Vertrieb, Projekt-Leiter, Buchhalter, Mitarbeiter
- CSRF-Schutz für Formulare, Passwort-Hashing, Audit-Log und API-Key-Endpunkt
- SQLite im Entwicklungsbetrieb; die Datenzugriffsschicht ist für die spätere Umstellung auf PostgreSQL bewusst isoliert

## Linux-Installation

```bash
git clone https://github.com/SvenK53/KADB.git
cd KADB
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export KADB_SECRET_KEY="ein-langer-zufaelliger-wert"
python app.py
```

Danach `http://127.0.0.1:5000` öffnen. Beim ersten Start führt `/setup` durch die Anlage des Administratorkontos. Es gibt absichtlich kein fest eingebautes Standardpasswort.

## Konfiguration

| Variable | Standard | Zweck |
|---|---|---|
| `KADB_DATABASE` | `./kadb.sqlite3` | Pfad zur SQLite-Datenbank |
| `KADB_SECRET_KEY` | zufällig je Prozess | für produktiven Betrieb fest setzen |
| `KADB_HOST` | `127.0.0.1` | Bind-Adresse |
| `KADB_PORT` | `5000` | Port |
| `KADB_SECURE_COOKIE` | `0` | auf `1` hinter HTTPS setzen |
| `KADB_DEBUG` | `0` | Entwicklungsmodus; produktiv ausgeschaltet lassen |

## Tests

```bash
pytest -q
```

## Architektur und Grenzen

Der aktuelle Stand ist ein funktionsfähiger MVP für den lokalen Debian/Linux-Entwicklungsbetrieb. Für einen produktiven Mehrbenutzerbetrieb sind insbesondere PostgreSQL, TLS-Terminierung, Secret-Management, Backup-/Restore-Tests, externe Benutzerverwaltung, Lasttests, DSGVO-Aufbewahrungskonzept und eine geprüfte E-Rechnungs-/ZUGFeRD-Implementierung noch projektspezifisch zu planen und abzunehmen. Der XML-Endpunkt ist deshalb ausdrücklich ein KADB-XML-Export und keine behauptete ZUGFeRD-Zertifizierung.

Die detaillierte Dokumentation liegt unter [`Docs/`](Docs/01_Uebersicht.md), einschließlich der API-Spezifikation [`Docs/14_OpenAPI.yaml`](Docs/14_OpenAPI.yaml).
