# 10 Implementierungsstand

Stand: 2026-09-01

## Umgesetzt

| Anforderungsbereich | Umsetzung |
|---|---|
| Kundenverwaltung | Anlage, Suche, Detailansicht, Bearbeitung, Löschung mit POST-Bestätigung; Adresse, Kontakte, USt-IdNr., Zahlungsbedingungen und Standardsätze |
| Auftragsverwaltung | Anlage, Suche/Filter, Detailansicht, Bearbeitung, Löschungsschutz; eindeutige Auftragsnummer, Pflichtbezug zum Kunden, Sortierung nach Auftragsnummer und Übernahme der Kunden-Standardsätze bei Neuanlage |
| Zeiterfassung | manueller Eintrag sowie Start-/Stop-Timer; Mitarbeiter, Zeitraum, Tätigkeit, Einsatzort, Pause, Kilometer, Tage, Abrechnungsart, Reisezeit und Stundenzettel-Ausgabe; neueste Einträge zuerst; Löschung nicht abgerechneter Einträge |
| Genehmigung | Status `eingereicht`, `genehmigt`, `abgelehnt`; Freigabe durch Admin oder Projekt-Leitung |
| Kosten | Stunden-, Tages-, Kilometer- und Materialkosten als nachvollziehbarer Netto-Roll-up |
| Rechnungen | Monatliche Zwischenrechnungen für laufende Aufträge; Schlussrechnungen für abgeschlossene Aufträge; Zeitraum, festgeschriebener MwSt.-Satz und Brutto in Rechnungstabelle |
| Exporte | CSV-/Excel-Reports, Excel-Export der Datenbanktabellen mit einem Reiter je Tabelle, XML-Rechnungsexport |
| Gestaltung | Firmenlogo in Navigation, An-/Ersteinrichtung und Rechnungsausgabe; Farbgestaltung auf das Logo abgestimmt |
| Import | Excel-Import im Exportformat; `INSERT OR IGNORE`, vorhandene Datensätze werden nicht überschrieben |
| Rollen | Admin, Vertrieb, Projekt-Leiter, Buchhalter, Mitarbeiter |
| Audit | Änderungsereignisse für zentrale Anlage, Änderung, Löschung, Login, Timer und Status |
| API | `GET /api/v1/health`, API-Key-geschützter Auftragsabruf und mobile Zeiterfassung unter `GET/POST /api/v1/zeiten`; inklusive Einsatzort, Abrechnungsart, Reisezeit und Stundenzettel-Option; OpenAPI-Datei unter `Docs/14_OpenAPI.yaml` |
| Sicherheit | CSRF-Schutz für HTML-POSTs, Passwort-Hashing, sichere Session-Optionen, keine Standardpasswörter im Quelltext |

## Bewusst noch offen

- produktive PostgreSQL-/Read-Replica-Umstellung
- TLS-1.3-Terminierung und Verschlüsselung ruhender Daten auf Infrastruktur-Ebene
- belastbare SLA-, Backup-, RPO- und Restore-Abnahme
- DSGVO-Aufbewahrungs- und Löschkonzept
- echte, extern validierte ZUGFeRD-/Factur-X-PDF/A-3-Ausgabe; der aktuelle XML-Endpunkt ist ein klar gekennzeichneter KADB-XML-Export
- weitere API-Ressourcen für Kunden, Aufträge und Timer; API-Key-Verteilung bleibt administrativ und wird nur einmal angezeigt
- Mehrsprachigkeit Deutsch/Englisch und Währungsverwaltung

Diese Punkte sind keine stillschweigend erfüllten Anforderungen. Sie benötigen vor Produktivbetrieb ein eigenes Design, eine technische Prüfung und eine Abnahme.
