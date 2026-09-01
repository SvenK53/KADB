# 05 Use-Case-Flows (Kurzbeschreibung)

## 5.1 Kunde anlegen

1. Benutzer öffnet die Kundenverwaltung.
2. Benutzer gibt Firmenname, Kundennummer, Ansprechpartner, Kontakte, USt-IdNr. und Steuersatz ein.
3. System prüft Pflichtfelder.
4. System speichert den Kundendatensatz.
5. System zeigt die Kundenliste an.

## 5.2 Auftrag anlegen

1. Benutzer öffnet die Auftragsverwaltung.
2. Benutzer gibt eine eindeutige Auftragsnummer ein.
3. Benutzer wählt einen bestehenden Kunden aus.
4. Benutzer ergänzt Kundenbestellnummer, Ansprechpartner, Bezeichnung und Beschreibung.
5. Benutzer ergänzt Zeitraum, Status und Netto-Sätze für Stunde, Tag und Kilometer sowie den Materialwert.
6. System prüft Auftragsnummer, Kundenzuordnung und Pflichtfelder.
7. System speichert den Auftrag.
8. System zeigt den Auftrag in der Auftragsliste an.

## 5.3 Zeiteintrag erfassen

1. Mitarbeiter wählt einen aktiven Auftrag.
2. Mitarbeiter gibt Start-/Endzeit ein oder startet einen Timer.
3. System prüft, ob der Auftrag aktiv ist.
4. Zeiteintrag wird mit Status `eingereicht` gespeichert.
5. Aufwand und Kosten werden im Auftrag berücksichtigt.

## 5.4 Rechnung erzeugen

1. Buchhalter wählt einen abgeschlossenen Auftrag.
2. System berücksichtigt genehmigte Zeiteinträge, Tageseinheiten, Kilometer, Material und Festpreise.
3. System berechnet Netto-Zwischensummen.
4. System übernimmt den geltenden Steuersatz und speichert ihn im Rechnungsdatensatz.
5. System berechnet die Umsatzsteuer und den Bruttobetrag.
6. System erzeugt eine PDF-Rechnung und optional einen XML-/Buchungsexport.

## 5.5 Reporting

1. Benutzer definiert Zeitraum und Filter für Kunde, Auftrag oder Mitarbeiter.
2. Backend aggregiert Zeiten, Sätze, Kilometer und Materialwerte.
3. System zeigt Kennzahlen im Dashboard an.
4. Ergebnis kann als Excel-, CSV- oder PDF-Report exportiert werden.
