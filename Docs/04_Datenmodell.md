# 04 Datenmodell (logisches Schema)

| Tabelle | Schlüssel | Wichtige Attribute | Beziehung |
|---|---|---|---|
| Kunde | `kunde_id` (PK) | `kundennummer`, name, adresse, `ust_id`, steuersatz, zahlungsbedingungen | 1-N zu Auftrag |
| Auftrag | `auftrag_id` (PK) | `auftragsnummer` (UNIQUE), `kunde_id` (FK), kundenbestellnummer, ansprechpartner, bezeichnung, beschreibung, start_datum, ende_datum, status, stundensatz_netto, tagessatz_netto, kilometersatz_netto, materialwert_netto | N-1 zu Kunde, 1-N zu Zeiteintrag, 1-N zu Stundensatz |
| Mitarbeiter | `mitarbeiter_id` (PK) | name, email, rolle | 1-N zu Zeiteintrag, N-N zu Stundensatz |
| Zeiteintrag | `eintrag_id` (PK) | `auftrag_id` (FK), `mitarbeiter_id` (FK), datum, start_zeit, ende_zeit, beschreibung, status | N-1 zu Auftrag, N-1 zu Mitarbeiter |
| Stundensatz | `satz_id` (PK) | `auftrag_id` (FK, opt.), `mitarbeiter_id` (FK, opt.), preis_pro_stunde | Zuordnung zu Auftrag und/oder Mitarbeiter |
| Rechnung | `rechnung_id` (PK) | `auftrag_id` (FK), datum, gesamtbetrag_netto, mwst_satz, gesamtbetrag_brutto, status | N-1 zu Auftrag; verwendeter MwSt.-Satz wird festgeschrieben |
| Benutzer | `user_id` (PK) | login, passwort_hash, `rolle_id` (FK) | Zuordnung zu Rolle |
| Rolle | `rolle_id` (PK) | name, beschreibung | 1-N zu Benutzer |
| AuditLog | `log_id` (PK) | `user_id`, tabelle, aktion, datum, details | Protokollierung aller Änderungen |

## Auftragsbeziehung

```text
Kunde 1 ───── n Auftrag
Auftrag 1 ───── n Zeiteintrag
Auftrag 1 ───── n Stundensatz
Auftrag 1 ───── n Rechnung
```

## Regeln

- `Auftrag.auftragsnummer` ist eindeutig.
- `Auftrag.kunde_id` ist Pflichtfeld und referenziert `Kunde.kunde_id`.
- `stundensatz_netto`, `tagessatz_netto`, `kilometersatz_netto` und `materialwert_netto` werden als numerische Nettowerte gespeichert.
- Der für eine Rechnung verwendete Steuersatz wird in der Rechnung gespeichert, damit spätere Änderungen am Kundenstamm historische Rechnungen nicht verändern.
