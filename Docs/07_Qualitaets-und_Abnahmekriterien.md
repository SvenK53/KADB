# 07 Qualitäts- und Abnahmekriterien

| Kriterium | Messgröße | Akzeptanzkriterium |
|---|---|---|
| Vollständigkeit der Daten | Pflichtfelder | Kein fehlender Wert bei Pflichtfeldern. Auftrag ohne Kunde oder Auftragsnummer darf nicht gespeichert werden. |
| Eindeutigkeit | Auftragsnummer | Doppelte Auftragsnummern werden abgewiesen. |
| Kundenbezug | Auftrag-Kunde-Beziehung | Jeder Auftrag ist genau einem bestehenden Kunden zugeordnet. |
| Netto-Werte | Satz- und Materialfelder | Stundensatz, Tagessatz, Kilometersatz und Materialwert werden numerisch als Nettowerte gespeichert. |
| Zeiteintrag-Genauigkeit | Abweichung zwischen Timer und manueller Eingabe | Zielwert ± 5 Minuten; Fehlerrate < 5 %. |
| Rechnungs-Automatisierung | Rechnungen ohne manuelle Nachkorrektur | 95 % aller Rechnungen ohne manuelle Nachkorrektur; < 5 % manueller Eingriffe. |
| Historische Rechnungsdaten | Festgeschriebener Steuersatz | Änderung am Kunden-Steuersatz verändert keine bereits erstellte Rechnung. |
| Performance | Seiten-Ladezeit bei 10.000 Zeiteinträgen | 95 % der Anfragen unter 300 ms. |
| Sicherheit | Penetrationstest | Keine kritischen Findings; alle Findings maximal Medium oder Low. |
| Usability | SUS-Score | SUS-Score ≥ 80 im Pilot-Run. |
| Datenlöschung | Löschaktion | Löschen erfolgt nicht über einen einfachen GET-Link, sondern über eine bestätigte POST-Aktion. |
