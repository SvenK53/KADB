# 02_Fachliche Kernfunktionen

| ID | Funktionsbereich | Beschreibung | Eingaben | Ergebnis |
|----|------------------|--------------|----------|----------|
| FR‑001 | Kundenverwaltung | Stammdaten anlegen, ändern, löschen, suchen. | Firmenname, Ansprechpartner, Adresse, Kontakte, USt‑ID, Zahlungsbedingungen | Kunden‑Datensatz mit eindeutiger Kunden‑ID |
| FR‑002 | Auftragsverwaltung | Aufträge zu Kunden anlegen, bearbeiten, Status setzen. | Kunden‑ID, Auftrags‑Nummer, Bezeichnung, Projektbeschreibung, Start‑/Enddatum, Preis‑/Leistungsmodell | Auftrags‑Datensatz, Zuordnung zu Kunde |
| FR‑003 | Arbeitszeiterfassung | Mitarbeiter buchen Arbeitszeit zu Aufträgen (Start/Stop oder manuell). | Mitarbeiter‑ID, Auftrags‑ID, Datum, Start‑/Endzeit, Tätigkeitsbeschreibung, Aufwand | Zeiteintrag, Summen‑Update im Auftrags‑Tracking |
| FR‑004 | Stundensatz‑Management | Definition von Stammsätzen pro Kunde/Projekt bzw. pro Mitarbeiter. | Kunden‑ID, Auftrags‑ID, Mitarbeiter‑ID, Stückpreis (€/Std.) | Zuordnung von Satz zu Zeiteinträgen |
| FR‑006 | Auswertungen / Reports | Auftrags‑Kosten‑Übersicht, Mitarbeiter‑Auslastung, Kunden‑Umsatz, offene Rechnungen. | Zeitraum, Filter (Kunde, Projekt, Mitarbeiter) | PDF/Excel‑Report, Dashboard‑Charts |
| FR‑007 | Rechnungsstellung | Automatischer Rechnungs‑Export aus geprüften Zeiten + feste Preise. | Auftrags‑ID, Rechnungs‑Datum, MwSt‑Satz, Zahlungsziel | Rechnungs‑PDF, XML‑Export (ZUGFeRD), Buchungs‑Datensatz |
| FR‑008 | Schnittstellen | ERP‑Export (SAP, DATEV), REST‑API für Mobile‑App. | API‑Calls, Dateiexporte | JSON/XML, CSV |
| FR‑009 | Benutzer‑ & Rollen‑Management | Rollen: Admin, Vertrieb, Projekt‑Leiter, Buchhalter, Mitarbeiter. | Benutzer‑Stammdaten, Rollenzuweisung | Zugriffskontrolle (CRUD‑Rechte) |
| FR‑010 | Audit‑Log | Protokollierung aller Änderungen (Who, When, What). | – | Log‑Eintrag, exportierbar |