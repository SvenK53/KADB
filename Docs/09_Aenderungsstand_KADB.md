# 09 Änderungsstand KADB

## Zweck

Dieses Dokument ergänzt die bisherige KADB-Dokumentation um die im Entwicklungsgespräch festgelegten Entscheidungen und den aktuell umgesetzten Entwicklungsstand.

Die vorhandenen Dokumente beschreiben bereits Kundenverwaltung, Auftragsverwaltung, Arbeitszeiterfassung, Stundensatz-Management, Rechnungsstellung, Reporting, Rollen/Rechte und Audit-Log. Diese Funktionsbereiche bleiben bestehen.

## Entwicklungsstrategie

Die Anwendung wird schrittweise als MVP entwickelt. Die ersten Ausbaustufen werden bewusst klein gehalten und nach jedem funktionierenden Schritt mit Git versioniert.

Aktueller technischer Entwicklungsstand:

- Betriebssystem: Debian
- Programmiersprache: Python
- Web-Framework: Flask
- Datenbank im Entwicklungsprototyp: SQLite
- Versionsverwaltung: Git
- lokale virtuelle Python-Umgebung: `.venv`

Die Umstellung auf eine produktive Mehrbenutzer-Datenbank, beispielsweise PostgreSQL, bleibt eine spätere Betriebsentscheidung.

## Kundenstammdaten

Der Kundenstammsatz enthält aktuell folgende Felder:

| Feld | Beschreibung |
|---|---|
| `id` | Technischer Primärschlüssel |
| `kundennummer` | Interne Kundennummer; für bestehende Datensätze werden Nummern im Format `K-00001` erzeugt |
| `name` | Firmenname; Pflichtfeld |
| `ansprechpartner` | Ansprechpartner im Kundenstamm |
| `email` | E-Mail-Adresse |
| `telefon` | Telefonnummer |
| `ust_id` | Umsatzsteuer-Identifikationsnummer |
| `steuersatz` | Standard-Steuersatz des Kunden in Prozent; Standardwert `19.0` |

Die Kundenverwaltung unterstützt im Entwicklungsprototyp:

- Kunden anlegen
- Kunden auflisten
- Kundendetails anzeigen
- Kunden bearbeiten
- Kunden löschen

## Auftragsdaten

Ein Auftrag muss genau einem bestehenden Kunden zugeordnet werden. Ein Kunde kann mehrere Aufträge besitzen.

```text
Kunde 1 ───── n Auftrag
```

Die Auftragsnummer ist eindeutig und wird durch die Datenbank abgesichert.

Der Auftrag enthält aktuell folgende Felder:

| Feld | Beschreibung |
|---|---|
| `id` | Technischer Primärschlüssel |
| `auftragsnummer` | Eindeutige Auftragsnummer; Pflichtfeld |
| `kunde_id` | Pflichtreferenz auf `kunden.id` |
| `kundenbestellnummer` | Bestell- oder Referenznummer des Kunden |
| `ansprechpartner` | Ansprechpartner für diesen konkreten Auftrag |
| `bezeichnung` | Kurzbezeichnung; Pflichtfeld |
| `beschreibung` | Beschreibung der Leistung oder des Projekts |
| `start_datum` | Startdatum |
| `ende_datum` | Enddatum |
| `status` | Standardwert `offen`; weitere Werte im Prototyp: `pausiert`, `abgeschlossen` |
| `stundensatz` | Netto-Abrechnungssatz pro Stunde |
| `tagessatz` | Netto-Abrechnungssatz pro Tag |
| `kilometersatz` | Netto-Abrechnungssatz pro Kilometer |
| `materialwert` | Netto-Materialwert des Auftrags |

## Netto-/Brutto-Regel

Die folgenden Auftragswerte werden als Nettowerte in Euro gespeichert:

- Stundensatz
- Tagessatz
- Kilometersatz
- Materialwert

Beispielwerte:

```text
Stundensatz:   85.00
Tagessatz:    650.00
Kilometersatz:  0.45
Materialwert: 1250.00
```

Der Steuersatz wird bei der späteren Rechnungsstellung berücksichtigt. Der für eine Rechnung tatsächlich verwendete Steuersatz muss zusätzlich im Rechnungsdatensatz gespeichert werden, damit spätere Änderungen am Kundenstamm bereits erstellte Rechnungen nicht verändern.

## Aktuelle Oberfläche

Die Auftragsliste soll mindestens folgende Angaben anzeigen:

- Auftragsnummer
- Kunde
- Kundenbestellnummer
- Ansprechpartner
- Bezeichnung
- Stundensatz netto
- Tagessatz netto
- Kilometersatz netto
- Materialwert netto
- Status

Die Auftragsnummer und die Kundennummer dienen als wesentliche Referenzen in der Oberfläche.

## Datenbankmigration

Da die Entwicklungsdatenbank bereits existieren kann, werden neue Spalten nicht nur über `CREATE TABLE` definiert. Beim Start wird geprüft, ob erforderliche Spalten vorhanden sind. Fehlende Spalten werden per `ALTER TABLE` ergänzt.

Für den Tagessatz gilt bei bestehenden Aufträgen:

```text
tagessatz = 0.00
```

Vor produktiver Nutzung sind zusätzlich Datenbankmigrationen mit nachvollziehbaren Versionsständen zu etablieren.

## Sicherheits- und Qualitätsregeln

- Auftragsnummern müssen eindeutig sein.
- Die Kundenzuordnung ist Pflicht.
- Netto-Werte werden als Zahlen gespeichert, nicht als formatierte Texte mit Währungssymbol.
- Löschen wird über eine bestätigte POST-Aktion ausgeführt.
- Passwörter, Tokens, API-Schlüssel und andere Geheimnisse dürfen nicht in Git gespeichert werden.
- Nach jedem funktionierenden Entwicklungsschritt wird ein Git-Commit erstellt.
- Vor größeren Änderungen wird ein Sicherungs-Branch angelegt.
- `git reset --hard` und erzwungene Pushes werden nur bewusst eingesetzt.

## Git-Arbeitsablauf im Projekt

```bash
cd /home/sven/KA-Projekte/Anwendungsentwicklung/KADB
source .venv/bin/activate
python -m py_compile app.py
python app.py
```

Nach erfolgreichem Test:

```bash
git status
git diff
git add app.py templates/
git commit -m "Beschreibung der Änderung"
git status
```

Der aktuelle Haupt-Branch im Entwicklungsstand heißt `master`.

## Noch nicht umgesetzt

Die folgenden Bereiche gehören zum weiteren Ausbau:

- Auftragsdetailansicht mit vollständiger Navigation
- Auftrag bearbeiten und löschen
- Arbeitszeiterfassung
- Genehmigungsprozess für Zeiteinträge
- Kostenberechnung aus Zeit, Kilometerleistung und Material
- Rechnungsstellung mit festgeschriebenem Rechnungssteuersatz
- PDF-, Excel- und XML-Export
- Benutzer- und Rollenverwaltung
- Audit-Log
- PostgreSQL für Mehrbenutzerbetrieb
- automatisierte Tests
- produktive Sicherheitskonfiguration
- Backups und Wiederherstellungsverfahren
