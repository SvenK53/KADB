# 05_Use‑Case‑Flows (Kurzbeschreibung)

## 6.1 Zeiteintrag erfassen
1. Mitarbeiter wählt Auftrag → Eingabe Start/Endzeit oder Timer starten.  
2. System prüft, ob Auftrag aktiv ist.  
3. Zeiteintrag wird mit Status *eingereicht* gespeichert. 

## 6.2 Rechnung erzeugen
1. Buchhalter wählt abgeschlossenen Auftrag mit *genehmigten* Zeiteinträgen.  
2. System berechnet Aufwand × Stundensatz + Festpreise.  
3. MwSt. wird anhand Kundendaten (USt‑ID) berechnet.  
4. PDF‑Rechnung wird generiert und als Buchungsdatensatz exportiert.

## 6.3 Reporting
1. Nutzer definiert Zeitraum und Filter (Kunde, Projekt, Mitarbeiter).  
2. Backend aggregiert Zeiteinträge, wendet Stundensätze an und erzeugt Kennzahlen.  
3. Ergebnis wird als Dashboard‑Kachel + optionaler Export (Excel, CSV) dargestellt.