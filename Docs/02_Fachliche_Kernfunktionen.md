# 02 Fachliche Kernfunktionen

| ID | Funktionsbereich | Beschreibung | Eingaben | Ergebnis |
|---|---|---|---|---|
| FR-001 | Kundenverwaltung | Stammdaten anlegen, ändern, löschen und suchen. | Firmenname, Kundennummer, Ansprechpartner, Adresse, Kontakte, USt-IdNr., Steuersatz, Zahlungsbedingungen | Kundendatensatz mit eindeutiger Kunden-ID |
| FR-002 | Auftragsverwaltung | Aufträge zu Kunden anlegen, bearbeiten und im Status verwalten. | Eindeutige Auftragsnummer, Kunden-ID, Kundenbestellnummer, Ansprechpartner, Bezeichnung, Projektbeschreibung, Start-/Enddatum, Status, Netto-Sätze und Materialwert | Auftragsdatensatz mit verpflichtender Kundenzuordnung |
| FR-003 | Arbeitszeiterfassung | Mitarbeiter buchen Arbeitszeit zu Aufträgen (Start/Stop oder manuell). | Mitarbeiter-ID, Auftrags-ID, Datum, Start-/Endzeit, Tätigkeitsbeschreibung, Aufwand | Zeiteintrag und Aktualisierung der Auftragssummen |
| FR-004 | Satz-Management | Definition von Abrechnungssätzen auf Kunden-, Auftrags- oder Mitarbeiterebene. | Kunden-ID, Auftrags-ID, Mitarbeiter-ID, Stunden-, Tages- oder Kilometersatz | Zuordnung des Satzes zu Zeiteinträgen oder Leistungen |
| FR-005 | Auftragskosten | Ermittlung der Netto-Kosten aus Zeit, Tagen, Kilometern und Material. | Zeiteinträge, Stundensatz, Tagessatz, Kilometer, Kilometersatz, Materialwert | Nachvollziehbare Netto-Kostenübersicht |
| FR-006 | Auswertungen / Reports | Auftrags-Kostenübersicht, Mitarbeiterauslastung, Kundenumsatz und offene Rechnungen. | Zeitraum, Filter für Kunde, Projekt und Mitarbeiter | Dashboard sowie PDF-/Excel-/CSV-Report |
| FR-007 | Rechnungsstellung | Rechnungsexport aus geprüften Zeiten, Leistungen, Material und festen Preisen. | Auftrags-ID, Rechnungsdatum, Netto-Positionen, MwSt.-Satz, Zahlungsziel | Rechnungs-PDF, XML-Export (ZUGFeRD) und Buchungsdatensatz |
| FR-008 | Schnittstellen | ERP-Export und REST-API für eine Mobile-App. | API-Aufrufe, Dateiimporte und -exporte | JSON, XML oder CSV |
| FR-009 | Benutzer- & Rollen-Management | Rollen: Admin, Vertrieb, Projekt-Leiter, Buchhalter und Mitarbeiter. | Benutzerdaten und Rollenzuweisung | Rollenbasierte Zugriffskontrolle |
| FR-010 | Audit-Log | Protokollierung aller Änderungen. | Benutzer, Zeitpunkt, Tabelle, Aktion, Details | Nachvollziehbarer und exportierbarer Log-Eintrag |
| FR-11 | Import / Export |  Daten Import Export in eine Excel Datei.   |   Dateiname und Pfad angeben, wird als Voreinstellung gespeichert.   |   Die Tabellen werden in unterschiedliche Reiter exportiert. Der Import erfolgt über das gleiche Format. Vorhandene Datensärtze werden nicht überschrieben.   |

## Auftragsregeln

- Die Auftragsnummer ist eindeutig und darf nicht doppelt vergeben werden.
- Die Zuordnung zu einem bestehenden Kunden ist Pflicht.
- Ein Kunde kann mehrere Aufträge besitzen.
- Kundenbestellnummer und Ansprechpartner werden auf Auftragsebene gespeichert.
- Stundensatz, Tagessatz, Kilometersatz und Materialwert werden als Nettowerte in Euro gespeichert.
- Der Steuersatz wird aus dem Kundenstamm verwendet und für jede Rechnung zusätzlich im Rechnungsdatensatz festgeschrieben.
