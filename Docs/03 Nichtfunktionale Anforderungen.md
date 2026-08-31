# 03_Nichtfunktionale Anforderungen

| ID | Kategorie | Beschreibung |
|----|-----------|--------------|
| NFR‑001 | Performance | Abfrage von Auftrags‑Kosten‑Übersicht ≤ 300 ms bei 10 000 Zeiteinträgen. |
| NFR‑002 | Skalierbarkeit | Horizontal skalierbare Datenbank (PostgreSQL + Read‑Replica) für bis zu 1 M Zeiteinträge. |
| NFR‑003 | Sicherheit | Rollenbasierte Zugriffskontrolle, TLS 1.3, Daten‑at‑Rest‑Verschlüsselung (AES‑256). |
| NFR‑004 | Verfügbarkeit | 99,9 % SLA, automatisierte Backups (stündlich) + 24 h‑RPO. |
| NFR‑005 | Usability | Responsive Web‑UI, mobile App‑Support, Drag‑&‑Drop für Zeiteinträge. |
| NFR‑006 | Compliance | DSGVO‑konforme Speicherung, Aufbewahrungsfristen 10 Jahre. |
| NFR‑007 | Internationalisierung | Mehrsprachige UI (Deutsch/Englisch), Währungs‑ und MwSt‑Unterstützung. |
| NFR‑008 | Wartbarkeit | Clean‑Architecture, OpenAPI‑Spec, automatisierte Unit‑/Integration‑Tests (≥ 80 % Coverage). |
| NFR‑009 | Open Source | Nutzung freie Datenbanken, freie Kompiler, lauffähig unter Linux |