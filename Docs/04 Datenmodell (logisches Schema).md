# 04_Datenmodell (logisches Schema)

| Tabelle | Schlüssel | Wichtige Attribute | Beziehung |
|---------|-----------|--------------------|-----------|
| Kunde | `kunde_id` (PK) | name, adresse, ust_id, zahlungsbedingungen | 1‑N zu **Auftrag** |
| Auftrag | `auftrag_id` (PK) | kunde_id (FK), bezeichnung, start_datum, ende_datum, status, vertragspreis | N‑1 zu **Kunde**, 1‑N zu **Zeiteintrag**, 1‑N zu **Stundensatz** |
| Mitarbeiter | `mitarbeiter_id` (PK) | name, email, rolle | 1‑N zu **Zeiteintrag**, N‑N zu **Stundensatz** |
| Zeiteintrag | `eintrag_id` (PK) | auftrag_id (FK), mitarbeiter_id (FK), datum, start_zeit, ende_zeit, beschreibung, status | N‑1 zu **Auftrag**, N‑1 zu **Mitarbeiter** |
| Stundensatz | `satz_id` (PK) | auftrag_id (FK, opt.), mitarbeiter_id (FK, opt.), preis_pro_stunde | N‑1 zu **Auftrag**, N‑1 zu **Mitarbeiter** |
| Rechnung | `rechnung_id` (PK) | auftrag_id (FK), datum, gesamtbetrag, mwst, status | 1‑1 zu **Auftrag** |
| Benutzer | `user_id` (PK) | login, passwort_hash, rolle_id (FK) | – |
| Rolle | `rolle_id` (PK) | name, beschreibung | – |
| AuditLog | `log_id` (PK) | user_id, tabelle, aktion, datum, details | – |