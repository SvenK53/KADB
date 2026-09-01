import hashlib
import sqlite3
from pathlib import Path

import pytest

import app as kadb


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test.sqlite3"
    monkeypatch.setattr(kadb, "DATABASE", db_path)
    kadb.app.config.update(TESTING=True, SECRET_KEY="test-secret")
    with kadb.app.test_client() as client:
        with kadb.app.app_context():
            kadb.init_database()
        yield client


def csrf(client, path="/setup"):
    response = client.get(path)
    assert response.status_code == 200
    with client.session_transaction() as session:
        return session["csrf_token"]


def create_admin(client):
    token = csrf(client)
    response = client.post(
        "/setup",
        data={"csrf_token": token, "login": "admin", "email": "admin@example.test", "password": "sicheres-test-passwort"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    token = csrf(client, "/login")
    response = client.post("/login", data={"csrf_token": token, "login": "admin", "password": "sicheres-test-passwort"}, follow_redirects=True)
    assert response.status_code == 200


def create_customer(client):
    with client.session_transaction() as session:
        token = session["csrf_token"]
    response = client.post(
        "/kunden/neu",
        data={"csrf_token": token, "kundennummer": "K-00001", "name": "Test GmbH", "steuersatz": "19", "stundensatz": "85", "tagessatz": "650", "kilometersatz": "0.45"},
        follow_redirects=True,
    )
    assert response.status_code == 200


def test_first_setup_and_login(client):
    create_admin(client)
    assert b"Dashboard" in client.get("/").data


def test_order_requires_customer_and_number_is_unique(client):
    create_admin(client)
    token = csrf(client, "/kunden")
    # Ohne Kunde darf der Auftrag nicht gespeichert werden.
    response = client.post("/auftraege/neu", data={"csrf_token": token, "auftragsnummer": "A-1", "bezeichnung": "Test"}, follow_redirects=True)
    assert b"Auftragsnummer, Kunde und Bezeichnung" in response.data
    create_customer(client)
    with client.session_transaction() as session:
        token = session["csrf_token"]
    payload = {"csrf_token": token, "auftragsnummer": "A-1", "kunde_id": "1", "bezeichnung": "Anlage prüfen", "status": "offen", "stundensatz": "85", "tagessatz": "650", "kilometersatz": "0.45", "materialwert": "10"}
    assert client.post("/auftraege/neu", data=payload).status_code == 302
    with client.session_transaction() as session:
        payload["csrf_token"] = session["csrf_token"]
    response = client.post("/auftraege/neu", data=payload, follow_redirects=True)
    assert b"existiert bereits" in response.data


def test_invoice_freezes_tax_rate(client):
    create_admin(client)
    create_customer(client)
    with client.session_transaction() as session:
        token = session["csrf_token"]
    order = {"csrf_token": token, "auftragsnummer": "A-2", "kunde_id": "1", "bezeichnung": "Validierung", "status": "abgeschlossen", "stundensatz": "100", "tagessatz": "0", "kilometersatz": "0", "materialwert": "100"}
    assert client.post("/auftraege/neu", data=order).status_code == 302
    with kadb.app.app_context():
        db = kadb.get_db()
        db.execute("UPDATE kunden SET steuersatz=7 WHERE id=1")
        db.commit()
        with client.session_transaction() as session:
            token = session["csrf_token"]
    response = client.post("/rechnungen", data={"csrf_token": token, "auftrag_id": "1", "datum": "2026-09-01", "zahlungsziel": "14"}, follow_redirects=True)
    assert response.status_code == 200
    with kadb.app.app_context():
        row = kadb.get_db().execute("SELECT mwst_satz FROM rechnungen WHERE auftrag_id=1").fetchone()
        assert row["mwst_satz"] == 7


def test_monthly_interim_invoice_bills_only_selected_unbilled_period(client):
    create_admin(client)
    create_customer(client)
    with client.session_transaction() as session:
        token = session["csrf_token"]
    order = {
        "csrf_token": token,
        "auftragsnummer": "A-MONAT",
        "kunde_id": "1",
        "bezeichnung": "Langläufer",
        "status": "offen",
        "stundensatz": "100",
        "tagessatz": "0",
        "kilometersatz": "0",
        "materialwert": "0",
    }
    assert client.post("/auftraege/neu", data=order).status_code == 302
    with kadb.app.app_context():
        db = kadb.get_db()
        employee_id = db.execute("SELECT mitarbeiter_id FROM benutzer WHERE login='admin'").fetchone()[0]
        db.execute(
            "INSERT INTO zeiteintraege (auftrag_id, mitarbeiter_id, datum, start_zeit, ende_zeit, status) VALUES (1, ?, '2026-08-31', '2026-08-31T08:00', '2026-08-31T10:00', 'genehmigt')",
            (employee_id,),
        )
        db.execute(
            "INSERT INTO zeiteintraege (auftrag_id, mitarbeiter_id, datum, start_zeit, ende_zeit, status) VALUES (1, ?, '2026-09-01', '2026-09-01T08:00', '2026-09-01T12:00', 'genehmigt')",
            (employee_id,),
        )
        db.commit()
        with client.session_transaction() as session:
            token = session["csrf_token"]
    response = client.post(
        "/rechnungen",
        data={
            "csrf_token": token,
            "typ": "zwischenrechnung",
            "auftrag_id": "1",
            "abrechnungsmonat": "2026-09",
            "datum": "2026-09-30",
            "zahlungsziel": "14",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    with kadb.app.app_context():
        db = kadb.get_db()
        invoice = db.execute("SELECT typ, abrechnung_von, abrechnung_bis, gesamtbetrag_netto FROM rechnungen").fetchone()
        times = db.execute("SELECT datum, rechnung_id FROM zeiteintraege ORDER BY datum").fetchall()
        assert invoice["typ"] == "zwischenrechnung"
        assert invoice["abrechnung_von"] == "2026-09-01"
        assert invoice["abrechnung_bis"] == "2026-09-30"
        assert invoice["gesamtbetrag_netto"] == 400.0
        assert times[0]["rechnung_id"] is None
        assert times[1]["rechnung_id"] == 1


def test_delete_is_post_only_and_csrf_protected(client):
    create_admin(client)
    create_customer(client)
    assert client.get("/kunden/1/loeschen").status_code == 405
    assert client.post("/kunden/1/loeschen", data={}).status_code == 400


def test_api_key_authentication(client):
    create_admin(client)
    key = "test-api-key"
    with kadb.app.app_context():
        db = kadb.get_db()
        db.execute("UPDATE benutzer SET api_token_hash=? WHERE login='admin'", (hashlib.sha256(key.encode()).hexdigest(),))
        db.execute("INSERT INTO kunden (kundennummer, name) VALUES ('K-API', 'API Kunde')")
        db.execute("INSERT INTO auftraege (auftragsnummer, kunde_id, bezeichnung, status) VALUES ('A-API', 1, 'API Auftrag', 'offen')")
        db.commit()
    assert client.get("/api/v1/auftraege").status_code == 401
    headers = {"X-API-Key": key}
    assert client.get("/api/v1/auftraege", headers=headers).status_code == 200
    response = client.post("/api/v1/zeiten", json={"auftrag_id": 1, "start_zeit": "2026-09-01T08:00", "ende_zeit": "2026-09-01T16:00", "pause_minuten": 30, "beschreibung": "Mobile Erfassung"}, headers=headers)
    assert response.status_code == 201
    assert response.json["status"] == "eingereicht"
