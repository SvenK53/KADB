# 13 Testkonzept

## Automatisiert

- Python-Syntaxprüfung mit `python -m py_compile app.py`
- Flask-Testclient für Login, Pflichtfelder, eindeutige Auftragsnummern, Kundenzuordnung, POST-Löschung und Rechnungssteuersatz
- Unit-Tests für Kostenberechnung und API-Authentifizierung

## Manuelle Abnahme

1. `/setup` auf leerer Datenbank aufrufen und Administratorkonto anlegen.
2. Kunden mit und ohne optionale Angaben anlegen; Suche und Detailansicht prüfen.
3. Auftrag ohne Kunde und mit doppelter Auftragsnummer ablehnen lassen.
4. Auftrag mit Kunde anlegen und Sätze als Nettowerte prüfen.
5. Timer starten, stoppen und Eintrag genehmigen.
6. Auftrag abschließen, Rechnung erzeugen und Steuersatz in der Rechnung kontrollieren.
7. Kundensteuersatz ändern; bestehende Rechnung darf sich nicht ändern.
8. PDF-/XML-/CSV-/Excel-Exporte öffnen.
9. Excel exportieren, einen neuen Datensatz ergänzen, importieren; vorhandene Zeilen dürfen nicht überschrieben werden.
10. Rollen und Zugriffe prüfen; Audit-Log kontrollieren.

## Noch erforderliche Nachweise vor Produktivbetrieb

Performance mit 10.000 Zeiteinträgen, Sicherheitsprüfung/Penetrationstest, Restore-Test, DSGVO-Prüfung, Mehrbenutzer-/PostgreSQL-Test und fachliche Prüfung einer normgerechten E-Rechnung.
