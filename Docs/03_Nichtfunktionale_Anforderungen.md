# 03 Nichtfunktionale Anforderungen

| ID | Kategorie | Beschreibung |
|---|---|---|
| NFR-001 | Performance | Abfrage der Auftrags-Kostenübersicht ≤ 300 ms bei 10.000 Zeiteinträgen. |
| NFR-002 | Skalierbarkeit | PostgreSQL und Read-Replica für bis zu 1 Mio. Zeiteinträge in der produktiven Ausbaustufe. |
| NFR-003 | Sicherheit | Rollenbasierte Zugriffskontrolle, TLS 1.3 und Verschlüsselung ruhender Daten mit AES-256. |
| NFR-004 | Verfügbarkeit | Zielwert 99,9 % SLA, automatisierte Backups und 24-h-RPO. |
| NFR-005 | Usability | Responsive Web-UI, Mobile-App-Unterstützung und einfache Erfassung von Zeiten und Auftragsleistungen. |
| NFR-006 | Compliance | DSGVO-konforme Speicherung und definierte Aufbewahrungsfristen. Die konkrete rechtliche Prüfung ist vor Produktivbetrieb erforderlich. |
| NFR-007 | Internationalisierung | Mehrsprachige UI Deutsch/Englisch sowie Unterstützung von Währungen und MwSt.-Sätzen. |
| NFR-008 | Wartbarkeit | Clean Architecture, OpenAPI-Spezifikation und automatisierte Unit-/Integrationstests mit Zielwert ≥ 80 % Coverage. |
| NFR-009 | Plattform | Nutzung freier Datenbanken und freier Compiler; Entwicklungs- und Zielbetrieb unter Debian/Linux. |
| NFR-010 | Datenintegrität | Eindeutige Auftragsnummern, verpflichtende Kundenzuordnung und nachvollziehbare Speicherung der Netto-Abrechnungssätze. |

## Entwicklungsstufen

Die Anforderungen NFR-001 bis NFR-009 sind Zielanforderungen für den weiteren Produktiv- und Mehrbenutzerausbau. Der aktuelle Prototyp verwendet Flask und SQLite unter Debian. Vor dem Produktivbetrieb sind Sicherheitskonzept, Backup, Berechtigungen, Lasttests und rechtliche Anforderungen nachzuweisen.
