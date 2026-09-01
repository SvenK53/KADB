from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import secrets
import sqlite3
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from functools import wraps
from pathlib import Path
from typing import Any

from flask import (
    Flask,
    Response,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

try:
    from openpyxl import Workbook, load_workbook
except ImportError:  # Excel-Funktionen liefern eine klare Fehlermeldung, falls optional nicht installiert.
    Workbook = None
    load_workbook = None

try:
    from weasyprint import HTML
except ImportError:
    HTML = None


BASE_DIR = Path(__file__).resolve().parent
DATABASE = Path(os.environ.get("KADB_DATABASE", BASE_DIR / "kadb.sqlite3"))
SECRET_KEY = os.environ.get("KADB_SECRET_KEY", "")

app = Flask(__name__)
app.config.update(
    SECRET_KEY=SECRET_KEY or secrets.token_hex(32),
    MAX_CONTENT_LENGTH=16 * 1024 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("KADB_SECURE_COOKIE", "0") == "1",
)

ROLE_NAMES = {
    "admin": "Admin",
    "vertrieb": "Vertrieb",
    "projektleiter": "Projekt-Leiter",
    "buchhalter": "Buchhalter",
    "mitarbeiter": "Mitarbeiter",
}
ORDER_STATUSES = ("offen", "pausiert", "abgeschlossen")
TIME_STATUSES = ("eingereicht", "genehmigt", "abgelehnt")
BILLING_TYPES = ("tagessatz", "stunden", "keine")
BILLING_LABELS = {"tagessatz": "Tagessatz", "stunden": "Stundenabrechnung", "keine": "Keine Abrechnung"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS rollen (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    beschreibung TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS mitarbeiter (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL DEFAULT '',
    rolle TEXT NOT NULL DEFAULT 'mitarbeiter',
    aktiv INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS benutzer (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    login TEXT NOT NULL UNIQUE,
    passwort_hash TEXT NOT NULL,
    rolle_id INTEGER NOT NULL,
    mitarbeiter_id INTEGER,
    api_token_hash TEXT,
    aktiv INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (rolle_id) REFERENCES rollen(id),
    FOREIGN KEY (mitarbeiter_id) REFERENCES mitarbeiter(id)
);
CREATE TABLE IF NOT EXISTS kunden (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kundennummer TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    strasse TEXT NOT NULL DEFAULT '',
    plz TEXT NOT NULL DEFAULT '',
    ort TEXT NOT NULL DEFAULT '',
    land TEXT NOT NULL DEFAULT 'Deutschland',
    ansprechpartner TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    telefon TEXT NOT NULL DEFAULT '',
    ust_id TEXT NOT NULL DEFAULT '',
    steuersatz REAL NOT NULL DEFAULT 19.0,
    zahlungsbedingungen TEXT NOT NULL DEFAULT '',
    stundensatz REAL NOT NULL DEFAULT 0.0,
    tagessatz REAL NOT NULL DEFAULT 0.0,
    kilometersatz REAL NOT NULL DEFAULT 0.0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS auftraege (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    auftragsnummer TEXT NOT NULL UNIQUE,
    kunde_id INTEGER NOT NULL,
    kundenbestellnummer TEXT NOT NULL DEFAULT '',
    ansprechpartner TEXT NOT NULL DEFAULT '',
    bezeichnung TEXT NOT NULL,
    beschreibung TEXT NOT NULL DEFAULT '',
    start_datum TEXT,
    ende_datum TEXT,
    status TEXT NOT NULL DEFAULT 'offen',
    stundensatz REAL NOT NULL DEFAULT 0.0,
    tagessatz REAL NOT NULL DEFAULT 0.0,
    kilometersatz REAL NOT NULL DEFAULT 0.0,
    materialwert REAL NOT NULL DEFAULT 0.0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (kunde_id) REFERENCES kunden(id)
);
CREATE TABLE IF NOT EXISTS zeiteintraege (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    auftrag_id INTEGER NOT NULL,
    mitarbeiter_id INTEGER NOT NULL,
    datum TEXT NOT NULL,
    start_zeit TEXT NOT NULL,
    ende_zeit TEXT,
    einsatzort TEXT NOT NULL DEFAULT '',
    pause_minuten REAL NOT NULL DEFAULT 0.0,
    rechnung_id INTEGER,
    kilometer REAL NOT NULL DEFAULT 0.0,
    tage REAL NOT NULL DEFAULT 0.0,
    abrechnungsart TEXT NOT NULL DEFAULT 'stunden',
    ist_reisezeit INTEGER NOT NULL DEFAULT 0,
    stundenzettel_ausgeben INTEGER NOT NULL DEFAULT 1,
    beschreibung TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'eingereicht',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (auftrag_id) REFERENCES auftraege(id),
    FOREIGN KEY (mitarbeiter_id) REFERENCES mitarbeiter(id)
);
CREATE TABLE IF NOT EXISTS rechnungen (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rechnungsnummer TEXT NOT NULL UNIQUE,
    auftrag_id INTEGER NOT NULL,
    datum TEXT NOT NULL,
    faellig_am TEXT,
    typ TEXT NOT NULL DEFAULT 'schlussrechnung',
    abrechnung_von TEXT,
    abrechnung_bis TEXT,
    gesamtbetrag_netto REAL NOT NULL,
    mwst_satz REAL NOT NULL,
    gesamtbetrag_brutto REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'entwurf',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (auftrag_id) REFERENCES auftraege(id)
);
CREATE TABLE IF NOT EXISTS rechnung_positionen (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rechnung_id INTEGER NOT NULL,
    bezeichnung TEXT NOT NULL,
    menge REAL NOT NULL,
    einzelpreis_netto REAL NOT NULL,
    betrag_netto REAL NOT NULL,
    FOREIGN KEY (rechnung_id) REFERENCES rechnungen(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    tabelle TEXT NOT NULL,
    aktion TEXT NOT NULL,
    datum TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    details TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (user_id) REFERENCES benutzer(id)
);
CREATE TABLE IF NOT EXISTS app_settings (
    schluessel TEXT PRIMARY KEY,
    wert TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_zeit_auftrag ON zeiteintraege(auftrag_id);
CREATE INDEX IF NOT EXISTS idx_zeit_mitarbeiter ON zeiteintraege(mitarbeiter_id);
CREATE INDEX IF NOT EXISTS idx_zeit_datum ON zeiteintraege(datum);
CREATE INDEX IF NOT EXISTS idx_audit_datum ON audit_log(datum);
"""


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        DATABASE.parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(DATABASE, timeout=30)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
        g.db.execute("PRAGMA busy_timeout = 30000")
        g.db.execute("PRAGMA journal_mode = WAL")
    return g.db


@app.teardown_appcontext
def close_db(_error: BaseException | None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_database() -> None:
    with app.app_context():
        db = get_db()
        db.executescript(SCHEMA)
        for key, label in ROLE_NAMES.items():
            db.execute(
                "INSERT OR IGNORE INTO rollen (name, beschreibung) VALUES (?, ?)",
                (key, label),
            )
        # Migration für Datenbanken aus dem bisherigen Prototyp.
        # SQLite erlaubt bei ALTER TABLE ADD COLUMN keinen nicht-konstanten
        # Default wie CURRENT_TIMESTAMP. Deshalb werden Zeitstempel zunächst
        # mit einem leeren Textwert ergänzt und anschließend gesetzt.
        def add_missing_columns(table: str, definitions: dict[str, str]) -> None:
            existing = {row[1] for row in db.execute(f"PRAGMA table_info({table})")}
            for column, definition in definitions.items():
                if column not in existing:
                    db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
                    existing.add(column)
                if column in {"created_at", "updated_at"}:
                    db.execute(
                        f"UPDATE {table} SET {column}=CURRENT_TIMESTAMP "
                        f"WHERE {column} IS NULL OR {column}=''"
                    )

        add_missing_columns(
            "kunden",
            {
                "kundennummer": "TEXT",
                "strasse": "TEXT NOT NULL DEFAULT ''",
                "plz": "TEXT NOT NULL DEFAULT ''",
                "ort": "TEXT NOT NULL DEFAULT ''",
                "land": "TEXT NOT NULL DEFAULT 'Deutschland'",
                "zahlungsbedingungen": "TEXT NOT NULL DEFAULT ''",
                "stundensatz": "REAL NOT NULL DEFAULT 0.0",
                "tagessatz": "REAL NOT NULL DEFAULT 0.0",
                "kilometersatz": "REAL NOT NULL DEFAULT 0.0",
                "created_at": "TEXT NOT NULL DEFAULT ''",
                "updated_at": "TEXT NOT NULL DEFAULT ''",
            },
        )
        # Ältere KADB-Versionen enthielten bei Aufträgen noch keine
        # Zeitstempel. Das Dashboard sortiert nach updated_at.
        add_missing_columns(
            "auftraege",
            {
                "created_at": "TEXT NOT NULL DEFAULT ''",
                "updated_at": "TEXT NOT NULL DEFAULT ''",
            },
        )
        add_missing_columns(
            "zeiteintraege",
            {
                "updated_at": "TEXT NOT NULL DEFAULT ''",
                "rechnung_id": "INTEGER",
                "einsatzort": "TEXT NOT NULL DEFAULT ''",
                "abrechnungsart": "TEXT NOT NULL DEFAULT 'stunden'",
                "ist_reisezeit": "INTEGER NOT NULL DEFAULT 0",
                "stundenzettel_ausgeben": "INTEGER NOT NULL DEFAULT 1",
            },
        )
        add_missing_columns(
            "rechnungen",
            {
                "typ": "TEXT NOT NULL DEFAULT 'schlussrechnung'",
                "abrechnung_von": "TEXT",
                "abrechnung_bis": "TEXT",
            },
        )

        # Falls alte Daten keine Nummer haben, werden sie eindeutig nummeriert.
        db.execute(
            "UPDATE kunden SET kundennummer = 'K-' || printf('%05d', id) "
            "WHERE kundennummer IS NULL OR kundennummer = ''"
        )
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_kunden_nummer ON kunden(kundennummer)")
        db.commit()


def money(value: Any) -> float:
    try:
        amount = Decimal(str(value or "0").replace(",", "."))
        return float(amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    except (InvalidOperation, ValueError):
        raise ValueError("Bitte einen gültigen Zahlenwert eingeben.")


def positive_money(value: Any) -> float:
    amount = money(value)
    if amount < 0:
        raise ValueError("Negative Werte sind nicht zulässig.")
    return amount


def parse_date(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise ValueError("Bitte ein gültiges Datum eingeben.")


def parse_datetime(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).isoformat(timespec="minutes")
    except ValueError:
        raise ValueError("Bitte Datum und Uhrzeit im gültigen Format eingeben.")


def month_range(value: str | None) -> tuple[str, str]:
    """Liefert den ersten und letzten Tag eines Monatsfeldes (YYYY-MM)."""
    if not value:
        raise ValueError("Für eine Zwischenrechnung muss ein Abrechnungsmonat angegeben werden.")
    try:
        first = date.fromisoformat(f"{value}-01")
    except ValueError:
        raise ValueError("Bitte einen gültigen Abrechnungsmonat auswählen.")
    if first.month == 12:
        next_month = date(first.year + 1, 1, 1)
    else:
        next_month = date(first.year, first.month + 1, 1)
    return first.isoformat(), (next_month - timedelta(days=1)).isoformat()


def get_role_id(name: str) -> int:
    row = get_db().execute("SELECT id FROM rollen WHERE name = ?", (name,)).fetchone()
    if not row:
        raise ValueError("Unbekannte Rolle.")
    return row["id"]


def current_user() -> sqlite3.Row | None:
    if "current_user" not in g:
        user_id = session.get("user_id")
        g.current_user = (
            get_db().execute(
                "SELECT b.*, r.name AS rollenname, m.name AS mitarbeitername "
                "FROM benutzer b JOIN rollen r ON r.id=b.rolle_id "
                "LEFT JOIN mitarbeiter m ON m.id=b.mitarbeiter_id WHERE b.id=? AND b.aktiv=1",
                (user_id,),
            ).fetchone()
            if user_id
            else None
        )
    return g.current_user


@app.context_processor
def inject_globals() -> dict[str, Any]:
    return {
        "current_user": current_user(),
        "today": date.today().isoformat(),
        "logo_uri": (BASE_DIR / "static" / "KA_Logo_3.png").as_uri(),
        "role_label": lambda value: ROLE_NAMES.get(value, value),
        "format_euro": lambda value: f"{float(value or 0):,.2f} €".replace(",", "X").replace(".", ",").replace("X", "."),
    }


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user():
            flash("Bitte anmelden, um fortzufahren.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def roles_required(*roles: str):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user()["rollenname"] not in roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


def csrf_token() -> str:
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


@app.context_processor
def inject_csrf() -> dict[str, Any]:
    return {"csrf_token": csrf_token}


def check_csrf() -> None:
    if request.form.get("csrf_token") != session.get("csrf_token"):
        abort(400, description="Ungültiges CSRF-Token.")


def audit(table: str, action: str, details: str = "", user_id: int | None = None) -> None:
    user = current_user()
    get_db().execute(
        "INSERT INTO audit_log (user_id, tabelle, aktion, details) VALUES (?, ?, ?, ?)",
        (user_id if user_id is not None else (user["id"] if user else None), table, action, details[:2000]),
    )


def form_data_customer() -> dict[str, Any]:
    return {
        "kundennummer": request.form.get("kundennummer", "").strip(),
        "name": request.form.get("name", "").strip(),
        "strasse": request.form.get("strasse", "").strip(),
        "plz": request.form.get("plz", "").strip(),
        "ort": request.form.get("ort", "").strip(),
        "land": request.form.get("land", "Deutschland").strip(),
        "ansprechpartner": request.form.get("ansprechpartner", "").strip(),
        "email": request.form.get("email", "").strip(),
        "telefon": request.form.get("telefon", "").strip(),
        "ust_id": request.form.get("ust_id", "").strip(),
        "steuersatz": positive_money(request.form.get("steuersatz", "19")),
        "zahlungsbedingungen": request.form.get("zahlungsbedingungen", "").strip(),
        "stundensatz": positive_money(request.form.get("stundensatz", "0")),
        "tagessatz": positive_money(request.form.get("tagessatz", "0")),
        "kilometersatz": positive_money(request.form.get("kilometersatz", "0")),
    }


def form_data_order() -> dict[str, Any]:
    customer_id = request.form.get("kunde_id", "").strip()
    customer_defaults: sqlite3.Row | None = None
    if customer_id:
        customer_defaults = get_db().execute(
            "SELECT stundensatz, tagessatz, kilometersatz FROM kunden WHERE id=?",
            (customer_id,),
        ).fetchone()

    def order_rate(field: str) -> float:
        raw = request.form.get(field)
        if raw is None or raw.strip() == "":
            return positive_money(customer_defaults[field] if customer_defaults else 0)
        return positive_money(raw)

    data = {
        "auftragsnummer": request.form.get("auftragsnummer", "").strip(),
        "kunde_id": customer_id,
        "kundenbestellnummer": request.form.get("kundenbestellnummer", "").strip(),
        "ansprechpartner": request.form.get("ansprechpartner", "").strip(),
        "bezeichnung": request.form.get("bezeichnung", "").strip(),
        "beschreibung": request.form.get("beschreibung", "").strip(),
        "start_datum": parse_date(request.form.get("start_datum")),
        "ende_datum": parse_date(request.form.get("ende_datum")),
        "status": request.form.get("status", "offen"),
        "stundensatz": order_rate("stundensatz"),
        "tagessatz": order_rate("tagessatz"),
        "kilometersatz": order_rate("kilometersatz"),
        "materialwert": positive_money(request.form.get("materialwert", "0")),
    }
    if not data["auftragsnummer"] or not data["kunde_id"] or not data["bezeichnung"]:
        raise ValueError("Auftragsnummer, Kunde und Bezeichnung sind Pflichtfelder.")
    if data["status"] not in ORDER_STATUSES:
        raise ValueError("Ungültiger Auftragsstatus.")
    return data


def order_with_totals(order_id: int) -> sqlite3.Row | None:
    return get_db().execute(
        "SELECT a.*, k.name AS kundenname, k.kundennummer, k.steuersatz, k.ust_id, "
        "k.strasse AS kundenstrasse, k.plz AS kundenplz, k.ort AS kundenort "
        "FROM auftraege a JOIN kunden k ON k.id=a.kunde_id WHERE a.id=?",
        (order_id,),
    ).fetchone()


def time_hours(row: sqlite3.Row) -> float:
    if not row["ende_zeit"]:
        return 0.0
    start = datetime.fromisoformat(row["start_zeit"])
    end = datetime.fromisoformat(row["ende_zeit"])
    return max(0.0, (end - start).total_seconds() / 3600 - float(row["pause_minuten"] or 0) / 60)


@app.template_filter("hours")
def hours_filter(entry: sqlite3.Row) -> str:
    return f"{time_hours(entry):.2f} h"


def billable_time_totals(rows: list[sqlite3.Row]) -> dict[str, float]:
    """Summiert Zeiteinträge gemäß der gewählten Abrechnungsart."""
    hours = days = kilometers = 0.0
    for row in rows:
        billing_type = row["abrechnungsart"] or "stunden"
        if billing_type == "keine":
            continue
        kilometers += float(row["kilometer"] or 0)
        if billing_type == "tagessatz":
            days += float(row["tage"] or 0)
        else:
            hours += time_hours(row)
    return {"hours": hours, "days": days, "kilometers": kilometers}


def order_costs(order_id: int) -> dict[str, float]:
    db = get_db()
    order = order_with_totals(order_id)
    rows = db.execute("SELECT * FROM zeiteintraege WHERE auftrag_id=? AND status != 'abgelehnt'", (order_id,)).fetchall()
    totals = billable_time_totals(rows)
    hours = totals["hours"]
    days = totals["days"]
    kilometers = totals["kilometers"]
    hourly = hours * float(order["stundensatz"])
    daily = days * float(order["tagessatz"])
    travel = kilometers * float(order["kilometersatz"])
    material = float(order["materialwert"])
    return {
        "hours": hours,
        "days": days,
        "kilometers": kilometers,
        "hourly": round(hourly, 2),
        "daily": round(daily, 2),
        "travel": round(travel, 2),
        "material": round(material, 2),
        "net": round(hourly + daily + travel + material, 2),
    }


@app.before_request
def prepare_request() -> None:
    if request.path.startswith("/static"):
        return
    init_database()


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("dashboard"))
    user_count = get_db().execute("SELECT COUNT(*) FROM benutzer").fetchone()[0]
    if request.method == "POST":
        check_csrf()
        login_name = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT b.*, r.name AS rollenname FROM benutzer b JOIN rollen r ON r.id=b.rolle_id "
            "WHERE b.login=? AND b.aktiv=1",
            (login_name,),
        ).fetchone()
        if user and check_password_hash(user["passwort_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            csrf_token()
            audit("benutzer", "login", f"login={login_name}")
            get_db().commit()
            return redirect(request.args.get("next") or url_for("dashboard"))
        flash("Anmeldung fehlgeschlagen.", "danger")
    return render_template("login.html", user_count=user_count)


@app.route("/setup", methods=["GET", "POST"])
def setup():
    if get_db().execute("SELECT COUNT(*) FROM benutzer").fetchone()[0]:
        return redirect(url_for("login"))
    if request.method == "POST":
        check_csrf()
        login_name = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        if len(login_name) < 3 or len(password) < 12:
            flash("Login muss mindestens 3 Zeichen, Passwort mindestens 12 Zeichen haben.", "danger")
        else:
            db = get_db()
            employee = db.execute("INSERT INTO mitarbeiter (name, email, rolle) VALUES (?, ?, 'admin') RETURNING id", (login_name, request.form.get("email", "").strip())).fetchone()
            db.execute(
                "INSERT INTO benutzer (login, passwort_hash, rolle_id, mitarbeiter_id) VALUES (?, ?, ?, ?)",
                (login_name, generate_password_hash(password), get_role_id("admin"), employee["id"]),
            )
            db.commit()
            flash("Administratorkonto erstellt. Sie können sich jetzt anmelden.", "success")
            return redirect(url_for("login"))
    return render_template("setup.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    check_csrf()
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def dashboard():
    db = get_db()
    stats = {
        "kunden": db.execute("SELECT COUNT(*) FROM kunden").fetchone()[0],
        "auftraege": db.execute("SELECT COUNT(*) FROM auftraege WHERE status != 'abgeschlossen'").fetchone()[0],
        "zeit_offen": db.execute("SELECT COUNT(*) FROM zeiteintraege WHERE status='eingereicht'").fetchone()[0],
        "rechnungen": db.execute("SELECT COUNT(*) FROM rechnungen WHERE status != 'bezahlt'").fetchone()[0],
    }
    recent_orders = db.execute(
        "SELECT a.*, k.name AS kundenname FROM auftraege a JOIN kunden k ON k.id=a.kunde_id ORDER BY a.updated_at DESC LIMIT 8"
    ).fetchall()
    return render_template("dashboard.html", stats=stats, recent_orders=recent_orders)


@app.route("/kunden")
@login_required
def kunden():
    search = request.args.get("q", "").strip()
    like = f"%{search}%"
    rows = get_db().execute(
        "SELECT * FROM kunden WHERE ?='' OR name LIKE ? OR kundennummer LIKE ? OR email LIKE ? ORDER BY kundennummer COLLATE NOCASE",
        (search, like, like, like),
    ).fetchall()
    return render_template("kunden.html", kunden=rows, search=search)


@app.route("/kunden/neu", methods=["GET", "POST"])
@roles_required("admin", "vertrieb", "projektleiter")
def neuer_kunde():
    if request.method == "POST":
        check_csrf()
        try:
            data = form_data_customer()
            if not data["name"]:
                raise ValueError("Der Firmenname ist ein Pflichtfeld.")
            if not data["kundennummer"]:
                data["kundennummer"] = f"K-{get_db().execute('SELECT COALESCE(MAX(id), 0)+1 FROM kunden').fetchone()[0]:05d}"
            db = get_db()
            fields = ", ".join(data)
            placeholders = ", ".join("?" for _ in data)
            db.execute(f"INSERT INTO kunden ({fields}) VALUES ({placeholders})", tuple(data.values()))
            audit("kunden", "create", data["kundennummer"])
            db.commit()
            flash("Kunde wurde angelegt.", "success")
            return redirect(url_for("kunden"))
        except (ValueError, sqlite3.IntegrityError) as exc:
            flash(f"Kunde konnte nicht gespeichert werden: {exc}", "danger")
    return render_template("kunde_form.html", kunde=None, title="Neuer Kunde")


@app.route("/kunden/<int:kunde_id>")
@login_required
def kunde_detail(kunde_id: int):
    customer = get_db().execute("SELECT * FROM kunden WHERE id=?", (kunde_id,)).fetchone()
    if not customer:
        abort(404)
    orders = get_db().execute("SELECT * FROM auftraege WHERE kunde_id=? ORDER BY auftragsnummer", (kunde_id,)).fetchall()
    return render_template("kunde_detail.html", kunde=customer, auftraege=orders)


@app.route("/kunden/<int:kunde_id>/bearbeiten", methods=["GET", "POST"])
@roles_required("admin", "vertrieb", "projektleiter")
def kunde_bearbeiten(kunde_id: int):
    db = get_db()
    customer = db.execute("SELECT * FROM kunden WHERE id=?", (kunde_id,)).fetchone()
    if not customer:
        abort(404)
    if request.method == "POST":
        check_csrf()
        try:
            data = form_data_customer()
            if not data["name"] or not data["kundennummer"]:
                raise ValueError("Firmenname und Kundennummer sind Pflichtfelder.")
            assignments = ", ".join(f"{field}=?" for field in data)
            db.execute(f"UPDATE kunden SET {assignments}, updated_at=CURRENT_TIMESTAMP WHERE id=?", (*data.values(), kunde_id))
            audit("kunden", "update", f"id={kunde_id}")
            db.commit()
            flash("Kunde wurde aktualisiert.", "success")
            return redirect(url_for("kunde_detail", kunde_id=kunde_id))
        except (ValueError, sqlite3.IntegrityError) as exc:
            flash(f"Kunde konnte nicht gespeichert werden: {exc}", "danger")
    return render_template("kunde_form.html", kunde=customer, title="Kunde bearbeiten")


@app.route("/kunden/<int:kunde_id>/loeschen", methods=["POST"])
@roles_required("admin", "vertrieb")
def kunde_loeschen(kunde_id: int):
    check_csrf()
    db = get_db()
    if db.execute("SELECT 1 FROM auftraege WHERE kunde_id=?", (kunde_id,)).fetchone():
        flash("Kunde kann nicht gelöscht werden, solange Aufträge zugeordnet sind.", "warning")
    else:
        db.execute("DELETE FROM kunden WHERE id=?", (kunde_id,))
        audit("kunden", "delete", f"id={kunde_id}")
        db.commit()
        flash("Kunde wurde gelöscht.", "success")
    return redirect(url_for("kunden"))


@app.route("/auftraege")
@login_required
def auftraege():
    search = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    like = f"%{search}%"
    rows = get_db().execute(
        "SELECT a.*, k.name AS kundenname, k.kundennummer FROM auftraege a JOIN kunden k ON k.id=a.kunde_id "
        "WHERE (?='' OR a.auftragsnummer LIKE ? OR a.bezeichnung LIKE ? OR k.name LIKE ?) "
        "AND (?='' OR a.status=?) ORDER BY a.auftragsnummer",
        (search, like, like, like, status, status),
    ).fetchall()
    return render_template("auftraege.html", auftraege=rows, search=search, selected_status=status, statuses=ORDER_STATUSES)


def save_order(order_id: int | None = None) -> int:
    data = form_data_order()
    db = get_db()
    if not db.execute("SELECT 1 FROM kunden WHERE id=?", (data["kunde_id"],)).fetchone():
        raise ValueError("Der ausgewählte Kunde existiert nicht.")
    fields = list(data)
    if order_id:
        assignments = ", ".join(f"{field}=?" for field in fields)
        db.execute(f"UPDATE auftraege SET {assignments}, updated_at=CURRENT_TIMESTAMP WHERE id=?", (*data.values(), order_id))
        audit("auftraege", "update", f"id={order_id}")
        return order_id
    placeholders = ", ".join("?" for _ in fields)
    cursor = db.execute(f"INSERT INTO auftraege ({', '.join(fields)}) VALUES ({placeholders})", tuple(data.values()))
    audit("auftraege", "create", data["auftragsnummer"])
    return int(cursor.lastrowid)


@app.route("/auftraege/neu", methods=["GET", "POST"])
@roles_required("admin", "vertrieb", "projektleiter")
def neuer_auftrag():
    if request.method == "POST":
        check_csrf()
        try:
            order_id = save_order()
            get_db().commit()
            flash("Auftrag wurde angelegt.", "success")
            return redirect(url_for("auftrag_detail", auftrag_id=order_id))
        except ValueError as exc:
            flash(f"Auftrag konnte nicht gespeichert werden: {exc}", "danger")
        except sqlite3.IntegrityError:
            flash("Die Auftragsnummer existiert bereits. Bitte eine andere Nummer verwenden.", "danger")
    customers = get_db().execute("SELECT id, kundennummer, name, stundensatz, tagessatz, kilometersatz FROM kunden ORDER BY kundennummer COLLATE NOCASE").fetchall()
    return render_template("auftrag_form.html", auftrag=None, kunden=customers, title="Neuer Auftrag")


@app.route("/auftraege/<int:auftrag_id>")
@login_required
def auftrag_detail(auftrag_id: int):
    order = order_with_totals(auftrag_id)
    if not order:
        abort(404)
    entries = get_db().execute(
        "SELECT z.*, m.name AS mitarbeitername FROM zeiteintraege z JOIN mitarbeiter m ON m.id=z.mitarbeiter_id "
        "WHERE z.auftrag_id=? ORDER BY z.datum DESC, z.start_zeit DESC",
        (auftrag_id,),
    ).fetchall()
    return render_template("auftrag_detail.html", auftrag=order, zeiteintraege=entries, kosten=order_costs(auftrag_id))


@app.route("/auftraege/<int:auftrag_id>/bearbeiten", methods=["GET", "POST"])
@roles_required("admin", "vertrieb", "projektleiter")
def auftrag_bearbeiten(auftrag_id: int):
    order = order_with_totals(auftrag_id)
    if not order:
        abort(404)
    if request.method == "POST":
        check_csrf()
        try:
            save_order(auftrag_id)
            get_db().commit()
            flash("Auftrag wurde aktualisiert.", "success")
            return redirect(url_for("auftrag_detail", auftrag_id=auftrag_id))
        except ValueError as exc:
            flash(f"Auftrag konnte nicht gespeichert werden: {exc}", "danger")
        except sqlite3.IntegrityError:
            flash("Die Auftragsnummer existiert bereits. Bitte eine andere Nummer verwenden.", "danger")
    customers = get_db().execute("SELECT id, kundennummer, name, stundensatz, tagessatz, kilometersatz FROM kunden ORDER BY kundennummer COLLATE NOCASE").fetchall()
    return render_template("auftrag_form.html", auftrag=order, kunden=customers, title="Auftrag bearbeiten")


@app.route("/auftraege/<int:auftrag_id>/loeschen", methods=["POST"])
@roles_required("admin", "vertrieb")
def auftrag_loeschen(auftrag_id: int):
    check_csrf()
    db = get_db()
    if db.execute("SELECT 1 FROM zeiteintraege WHERE auftrag_id=? UNION SELECT 1 FROM rechnungen WHERE auftrag_id=?", (auftrag_id, auftrag_id)).fetchone():
        flash("Auftrag kann wegen vorhandener Zeit- oder Rechnungsdaten nicht gelöscht werden.", "warning")
    else:
        db.execute("DELETE FROM auftraege WHERE id=?", (auftrag_id,))
        audit("auftraege", "delete", f"id={auftrag_id}")
        db.commit()
        flash("Auftrag wurde gelöscht.", "success")
    return redirect(url_for("auftraege"))


@app.route("/zeiten")
@login_required
def zeiten():
    db = get_db()
    filters = {"von": request.args.get("von", ""), "bis": request.args.get("bis", ""), "status": request.args.get("status", "")}
    query = "SELECT z.*, a.auftragsnummer, a.bezeichnung, m.name AS mitarbeitername FROM zeiteintraege z JOIN auftraege a ON a.id=z.auftrag_id JOIN mitarbeiter m ON m.id=z.mitarbeiter_id WHERE 1=1"
    params: list[Any] = []
    if filters["von"]:
        query += " AND z.datum >= ?"
        params.append(filters["von"])
    if filters["bis"]:
        query += " AND z.datum <= ?"
        params.append(filters["bis"])
    if filters["status"]:
        query += " AND z.status = ?"
        params.append(filters["status"])
    query += " ORDER BY z.datum DESC, z.start_zeit DESC"
    rows = db.execute(query, params).fetchall()
    open_timer = None
    if current_user()["mitarbeiter_id"]:
        open_timer = db.execute("SELECT z.*, a.auftragsnummer, a.bezeichnung FROM zeiteintraege z JOIN auftraege a ON a.id=z.auftrag_id WHERE z.mitarbeiter_id=? AND z.ende_zeit IS NULL", (current_user()["mitarbeiter_id"],)).fetchone()
    orders = db.execute("SELECT id, auftragsnummer, bezeichnung FROM auftraege WHERE status != 'abgeschlossen' ORDER BY auftragsnummer").fetchall()
    employees = db.execute("SELECT id, name FROM mitarbeiter WHERE aktiv=1 ORDER BY name").fetchall()
    return render_template("zeiten.html", zeiteintraege=rows, orders=orders, employees=employees, filters=filters, open_timer=open_timer, statuses=TIME_STATUSES, billing_types=BILLING_TYPES, billing_labels=BILLING_LABELS)


def format_date_de(value: str | None) -> str:
    if not value:
        return ""
    try:
        return date.fromisoformat(str(value)[:10]).strftime("%d.%m.%Y")
    except ValueError:
        return str(value)


@app.template_filter("date_de")
def date_de_filter(value: str | None) -> str:
    return format_date_de(value)


@app.route("/zeiten/stundenzettel", methods=["GET", "POST"])
@login_required
def stundenzettel():
    db = get_db()
    orders = db.execute(
        "SELECT a.id, a.auftragsnummer, a.bezeichnung, a.kundenbestellnummer, a.ansprechpartner, "
        "k.name AS kundenname, k.kundennummer FROM auftraege a JOIN kunden k ON k.id=a.kunde_id "
        "ORDER BY a.auftragsnummer"
    ).fetchall()
    employees = db.execute("SELECT id, name FROM mitarbeiter WHERE aktiv=1 ORDER BY name").fetchall()

    if request.method == "POST":
        check_csrf()
        try:
            order_id = int(request.form["auftrag_id"])
            order = db.execute(
                "SELECT a.*, k.name AS kundenname, k.kundennummer FROM auftraege a "
                "JOIN kunden k ON k.id=a.kunde_id WHERE a.id=?",
                (order_id,),
            ).fetchone()
            if not order:
                raise ValueError("Der ausgewählte Auftrag wurde nicht gefunden.")
            selected_ids = []
            for raw_id in request.form.getlist("entry_id"):
                entry_id = int(raw_id)
                if entry_id not in selected_ids:
                    selected_ids.append(entry_id)
            if not selected_ids:
                raise ValueError("Bitte mindestens einen Eintrag für den Stundenzettel auswählen.")

            entries = []
            for entry_id in selected_ids:
                row = db.execute(
                    "SELECT z.*, m.name AS mitarbeitername FROM zeiteintraege z "
                    "JOIN mitarbeiter m ON m.id=z.mitarbeiter_id "
                    "WHERE z.id=? AND z.auftrag_id=? AND z.ende_zeit IS NOT NULL",
                    (entry_id, order_id),
                ).fetchone()
                if not row:
                    continue
                start = parse_datetime(request.form.get(f"entry_{entry_id}_start") or row["start_zeit"])
                end = parse_datetime(request.form.get(f"entry_{entry_id}_ende") or row["ende_zeit"])
                if not start or not end:
                    raise ValueError(f"Start- und Endzeit für Eintrag {entry_id} sind erforderlich.")
                if datetime.fromisoformat(end) < datetime.fromisoformat(start):
                    raise ValueError(f"Endzeit für Eintrag {entry_id} liegt vor der Startzeit.")
                billing_type = request.form.get(f"entry_{entry_id}_abrechnungsart", row["abrechnungsart"] or "stunden")
                if billing_type not in BILLING_TYPES:
                    raise ValueError("Ungültige Abrechnungsart im Stundenzettel.")
                entry = {
                    "id": entry_id,
                    "datum": parse_date(request.form.get(f"entry_{entry_id}_datum") or row["datum"]),
                    "einsatzort": request.form.get(f"entry_{entry_id}_einsatzort", row["einsatzort"] or "").strip(),
                    "start_zeit": start,
                    "ende_zeit": end,
                    "pause_minuten": positive_money(request.form.get(f"entry_{entry_id}_pause", row["pause_minuten"] or 0)),
                    "beschreibung": request.form.get(f"entry_{entry_id}_beschreibung", row["beschreibung"] or "").strip(),
                    "abrechnungsart": billing_type,
                    "ist_reisezeit": bool(row["ist_reisezeit"]),
                    "mitarbeitername": row["mitarbeitername"],
                }
                entry["stunden"] = max(0.0, (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds() / 3600 - entry["pause_minuten"] / 60)
                entries.append(entry)
            if not entries:
                raise ValueError("Die ausgewählten Einträge sind nicht mehr verfügbar.")

            selected_employee = request.form.get("mitarbeiter_name", "").strip()
            if not selected_employee:
                names = sorted({entry["mitarbeitername"] for entry in entries})
                selected_employee = names[0] if len(names) == 1 else "Mehrere Mitarbeiter"
            pages = [entries[index:index + 18] for index in range(0, len(entries), 18)]
            if not pages:
                pages = [[]]
            for page in pages:
                page.extend([None] * (18 - len(page)))
            totals = {
                "stunden": sum(entry["stunden"] for entry in entries),
                "tage": sum(1 for entry in entries if entry["abrechnungsart"] == "tagessatz"),
            }
            pdf_data = {
                "order": order,
                "pages": pages,
                "totals": totals,
                "anlage": request.form.get("anlage", order["bezeichnung"] or "").strip(),
                "kontakt": request.form.get("kontakt", order["ansprechpartner"] or "").strip(),
                "bestellnummer": request.form.get("bestellnummer", order["kundenbestellnummer"] or "").strip(),
                "mitarbeiter_name": selected_employee,
                "bemerkung": request.form.get("bemerkung", "").strip(),
                "auftraggeber": request.form.get("auftraggeber", order["kundenname"] or "").strip(),
                "auftragnehmer": request.form.get("auftragnehmer", "Karsten Automation GmbH").strip(),
            }
            html = render_template("stundenzettel_druck.html", **pdf_data)
            if HTML is None:
                return Response(html, mimetype="text/html")
            pdf = HTML(string=html, base_url=str(BASE_DIR)).write_pdf()
            filename = f"Stundenzettel_{order['auftragsnummer']}.pdf"
            return send_file(io.BytesIO(pdf), mimetype="application/pdf", as_attachment=True, download_name=filename)
        except (ValueError, KeyError, sqlite3.IntegrityError) as exc:
            flash(f"Stundenzettel konnte nicht erzeugt werden: {exc}", "danger")
            return redirect(url_for("stundenzettel", auftrag_id=request.form.get("auftrag_id", "")))

    order_id = request.args.get("auftrag_id", type=int)
    von = request.args.get("von", "")
    bis = request.args.get("bis", "")
    employee_id = request.args.get("mitarbeiter_id", type=int)
    selected_order = next((order for order in orders if order["id"] == order_id), None)
    rows = []
    if selected_order:
        query = (
            "SELECT z.*, m.name AS mitarbeitername FROM zeiteintraege z "
            "JOIN mitarbeiter m ON m.id=z.mitarbeiter_id WHERE z.auftrag_id=? AND z.ende_zeit IS NOT NULL"
        )
        params: list[Any] = [order_id]
        if von:
            query += " AND z.datum >= ?"
            params.append(von)
        if bis:
            query += " AND z.datum <= ?"
            params.append(bis)
        if employee_id:
            query += " AND z.mitarbeiter_id = ?"
            params.append(employee_id)
        query += " ORDER BY z.datum DESC, z.start_zeit DESC"
        rows = db.execute(query, params).fetchall()
    return render_template(
        "stundenzettel.html",
        auftraege=orders,
        mitarbeiter=employees,
        zeiteintraege=rows,
        selected_order=selected_order,
        selected_order_id=order_id,
        selected_employee_id=employee_id,
        von=von,
        bis=bis,
        billing_labels=BILLING_LABELS,
    )


@app.route("/zeiten/neu", methods=["POST"])
@login_required
def zeit_neu():
    check_csrf()
    db = get_db()
    try:
        employee_id = int(request.form.get("mitarbeiter_id") or current_user()["mitarbeiter_id"] or 0)
        order_id = int(request.form["auftrag_id"])
        start = parse_datetime(request.form.get("start_zeit"))
        end = parse_datetime(request.form.get("ende_zeit"))
        if not employee_id or not start:
            raise ValueError("Mitarbeiter und Startzeit sind Pflichtfelder.")
        order = db.execute("SELECT status FROM auftraege WHERE id=?", (order_id,)).fetchone()
        if not order or order["status"] == "abgeschlossen":
            raise ValueError("Der Auftrag ist nicht aktiv.")
        if end and datetime.fromisoformat(end) < datetime.fromisoformat(start):
            raise ValueError("Endzeit muss nach der Startzeit liegen.")
        billing_type = request.form.get("abrechnungsart", "stunden")
        if billing_type not in BILLING_TYPES:
            raise ValueError("Ungültige Abrechnungsart.")
        values = (
            order_id,
            employee_id,
            request.form.get("datum") or start[:10],
            start,
            end,
            request.form.get("einsatzort", "").strip(),
            positive_money(request.form.get("pause_minuten", "0")),
            positive_money(request.form.get("kilometer", "0")),
            positive_money(request.form.get("tage", "0")),
            billing_type,
            1 if request.form.get("ist_reisezeit") else 0,
            1 if request.form.get("stundenzettel_ausgeben") else 0,
            request.form.get("beschreibung", "").strip(),
            "eingereicht",
        )
        db.execute(
            "INSERT INTO zeiteintraege (auftrag_id, mitarbeiter_id, datum, start_zeit, ende_zeit, einsatzort, pause_minuten, kilometer, tage, abrechnungsart, ist_reisezeit, stundenzettel_ausgeben, beschreibung, status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            values,
        )
        audit("zeiteintraege", "create", f"auftrag_id={order_id}")
        db.commit()
        flash("Zeiteintrag wurde gespeichert.", "success")
    except (ValueError, KeyError, sqlite3.IntegrityError) as exc:
        flash(f"Zeiteintrag konnte nicht gespeichert werden: {exc}", "danger")
    return redirect(request.referrer or url_for("zeiten"))


@app.route("/zeiten/timer/start", methods=["POST"])
@login_required
def timer_start():
    check_csrf()
    employee_id = current_user()["mitarbeiter_id"]
    if not employee_id:
        flash("Dem Benutzer ist kein Mitarbeiter zugeordnet.", "warning")
    elif get_db().execute("SELECT 1 FROM zeiteintraege WHERE mitarbeiter_id=? AND ende_zeit IS NULL", (employee_id,)).fetchone():
        flash("Es läuft bereits ein Timer.", "warning")
    else:
        order = get_db().execute("SELECT id FROM auftraege WHERE id=? AND status != 'abgeschlossen'", (request.form.get("auftrag_id"),)).fetchone()
        if order:
            now = datetime.now().isoformat(timespec="minutes")
            get_db().execute(
                "INSERT INTO zeiteintraege (auftrag_id, mitarbeiter_id, datum, start_zeit, einsatzort, ist_reisezeit, stundenzettel_ausgeben, beschreibung) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    order["id"],
                    employee_id,
                    now[:10],
                    now,
                    request.form.get("einsatzort", "").strip(),
                    1 if request.form.get("ist_reisezeit") else 0,
                    1 if request.form.get("stundenzettel_ausgeben") else 0,
                    request.form.get("beschreibung", "").strip(),
                ),
            )
            audit("zeiteintraege", "timer_start", f"auftrag_id={order['id']}")
            get_db().commit()
            flash("Timer gestartet.", "success")
    return redirect(url_for("zeiten"))


@app.route("/zeiten/timer/stop", methods=["POST"])
@login_required
def timer_stop():
    check_csrf()
    employee_id = current_user()["mitarbeiter_id"]
    timer = get_db().execute("SELECT id FROM zeiteintraege WHERE mitarbeiter_id=? AND ende_zeit IS NULL", (employee_id,)).fetchone()
    if timer:
        get_db().execute("UPDATE zeiteintraege SET ende_zeit=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (datetime.now().isoformat(timespec="minutes"), timer["id"]))
        audit("zeiteintraege", "timer_stop", f"id={timer['id']}")
        get_db().commit()
        flash("Timer gestoppt und zur Genehmigung eingereicht.", "success")
    return redirect(url_for("zeiten"))


@app.route("/zeiten/<int:entry_id>/status", methods=["POST"])
@roles_required("admin", "projektleiter")
def zeit_status(entry_id: int):
    check_csrf()
    status = request.form.get("status")
    if status not in TIME_STATUSES:
        abort(400)
    db = get_db()
    db.execute("UPDATE zeiteintraege SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (status, entry_id))
    audit("zeiteintraege", "status", f"id={entry_id},status={status}")
    db.commit()
    return redirect(request.referrer or url_for("zeiten"))


@app.route("/zeiten/<int:entry_id>/loeschen", methods=["POST"])
@login_required
def zeit_loeschen(entry_id: int):
    check_csrf()
    db = get_db()
    entry = db.execute("SELECT * FROM zeiteintraege WHERE id=?", (entry_id,)).fetchone()
    if not entry:
        abort(404)
    user = current_user()
    if user["rollenname"] not in {"admin", "projektleiter"} and entry["mitarbeiter_id"] != user["mitarbeiter_id"]:
        abort(403)
    if entry["rechnung_id"]:
        flash("Ein abgerechneter Zeiteintrag kann nicht gelöscht werden.", "warning")
    else:
        db.execute("DELETE FROM zeiteintraege WHERE id=?", (entry_id,))
        audit("zeiteintraege", "delete", f"id={entry_id}")
        db.commit()
        flash("Zeiteintrag wurde gelöscht.", "success")
    return redirect(request.referrer or url_for("zeiten"))


def invoice_lines(
    order_id: int,
    von: str | None = None,
    bis: str | None = None,
    include_material: bool = False,
) -> tuple[list[tuple[str, float, float, float]], list[int]]:
    """Ermittelt noch nicht abgerechnete Positionen und die zugehörigen Zeiten."""
    db = get_db()
    order = order_with_totals(order_id)
    query = (
        "SELECT * FROM zeiteintraege "
        "WHERE auftrag_id=? AND status != 'abgelehnt' "
        "AND ende_zeit IS NOT NULL AND rechnung_id IS NULL"
    )
    params: list[Any] = [order_id]
    if von:
        query += " AND datum >= ?"
        params.append(von)
    if bis:
        query += " AND datum <= ?"
        params.append(bis)
    rows = db.execute(query, params).fetchall()
    totals = billable_time_totals(rows)
    hours = totals["hours"]
    days = totals["days"]
    kilometers = totals["kilometers"]
    hourly = hours * float(order["stundensatz"])
    daily = days * float(order["tagessatz"])
    travel = kilometers * float(order["kilometersatz"])
    lines: list[tuple[str, float, float, float]] = []
    if hours:
        lines.append(("Arbeitszeit", hours, float(order["stundensatz"]), round(hourly, 2)))
    if days:
        lines.append(("Tageseinheiten", days, float(order["tagessatz"]), round(daily, 2)))
    if kilometers:
        lines.append(("Fahrtkilometer", kilometers, float(order["kilometersatz"]), round(travel, 2)))
    if include_material and float(order["materialwert"]):
        lines.append(("Material", 1.0, float(order["materialwert"]), round(float(order["materialwert"]), 2)))
    return lines, [int(row["id"]) for row in rows]


@app.route("/rechnungen", methods=["GET", "POST"])
@roles_required("admin", "buchhalter")
def rechnungen():
    db = get_db()
    if request.method == "POST":
        check_csrf()
        try:
            order_id = int(request.form["auftrag_id"])
            invoice_type = request.form.get("typ", "schlussrechnung")
            if invoice_type not in {"zwischenrechnung", "schlussrechnung"}:
                raise ValueError("Ungültige Rechnungsart.")
            order = order_with_totals(order_id)
            if not order:
                raise ValueError("Der ausgewählte Auftrag wurde nicht gefunden.")

            if invoice_type == "zwischenrechnung":
                von, bis = month_range(request.form.get("abrechnungsmonat"))
                include_material = False
            else:
                if order["status"] != "abgeschlossen":
                    raise ValueError("Eine Schlussrechnung kann nur für abgeschlossene Aufträge erzeugt werden.")
                if db.execute("SELECT 1 FROM rechnungen WHERE auftrag_id=? AND typ='schlussrechnung'", (order_id,)).fetchone():
                    raise ValueError("Für diesen Auftrag existiert bereits eine Schlussrechnung.")
                von = bis = None
                include_material = True

            lines, entry_ids = invoice_lines(order_id, von, bis, include_material=include_material)
            if not lines:
                raise ValueError("Für den gewählten Zeitraum sind keine noch nicht abgerechneten Positionen vorhanden.")
            net = round(sum(line[3] for line in lines), 2)
            tax = float(order["steuersatz"])
            gross = round(net * (1 + tax / 100), 2)
            invoice_date = parse_date(request.form.get("datum")) or date.today().isoformat()
            due = date.fromisoformat(invoice_date) + timedelta(days=int(request.form.get("zahlungsziel", "14")))
            base_number = request.form.get("rechnungsnummer", "").strip()
            if not base_number:
                base_number = (
                    f"ZR-{von[:7].replace('-', '')}-{order_id:04d}"
                    if invoice_type == "zwischenrechnung"
                    else f"R-{invoice_date.replace('-', '')}-{order_id:04d}"
                )
            number = base_number
            suffix = 2
            while db.execute("SELECT 1 FROM rechnungen WHERE rechnungsnummer=?", (number,)).fetchone():
                number = f"{base_number}-{suffix}"
                suffix += 1
            cur = db.execute(
                "INSERT INTO rechnungen (rechnungsnummer, auftrag_id, datum, faellig_am, typ, abrechnung_von, abrechnung_bis, gesamtbetrag_netto, mwst_satz, gesamtbetrag_brutto) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (number, order_id, invoice_date, due.isoformat(), invoice_type, von, bis, net, tax, gross),
            )
            invoice_id = cur.lastrowid
            for label, quantity, price, amount in lines:
                db.execute(
                    "INSERT INTO rechnung_positionen (rechnung_id, bezeichnung, menge, einzelpreis_netto, betrag_netto) VALUES (?, ?, ?, ?, ?)",
                    (invoice_id, label, quantity, price, amount),
                )
            if entry_ids:
                placeholders = ",".join("?" for _ in entry_ids)
                db.execute(
                    f"UPDATE zeiteintraege SET rechnung_id=?, updated_at=CURRENT_TIMESTAMP WHERE id IN ({placeholders})",
                    (invoice_id, *entry_ids),
                )
            audit("rechnungen", "create", number)
            db.commit()
            flash("Zwischenrechnung wurde erzeugt." if invoice_type == "zwischenrechnung" else "Schlussrechnung wurde erzeugt.", "success")
        except (ValueError, KeyError, sqlite3.IntegrityError) as exc:
            db.rollback()
            flash(f"Rechnung konnte nicht erzeugt werden: {exc}", "danger")
    invoices = db.execute("SELECT r.*, a.auftragsnummer, a.bezeichnung, k.name AS kundenname FROM rechnungen r JOIN auftraege a ON a.id=r.auftrag_id JOIN kunden k ON k.id=a.kunde_id ORDER BY r.datum DESC, r.id DESC").fetchall()
    orders = db.execute("SELECT a.id, a.auftragsnummer, a.status, a.bezeichnung, k.name AS kundenname FROM auftraege a JOIN kunden k ON k.id=a.kunde_id ORDER BY a.auftragsnummer").fetchall()
    return render_template("rechnungen.html", rechnungen=invoices, auftraege=orders, current_month=date.today().strftime("%Y-%m"))


@app.route("/rechnungen/<int:invoice_id>")
@roles_required("admin", "buchhalter")
def rechnung_detail(invoice_id: int):
    db = get_db()
    invoice = db.execute("SELECT r.*, a.auftragsnummer, a.bezeichnung, k.* FROM rechnungen r JOIN auftraege a ON a.id=r.auftrag_id JOIN kunden k ON k.id=a.kunde_id WHERE r.id=?", (invoice_id,)).fetchone()
    if not invoice:
        abort(404)
    lines = db.execute("SELECT * FROM rechnung_positionen WHERE rechnung_id=?", (invoice_id,)).fetchall()
    return render_template("rechnung_detail.html", rechnung=invoice, positionen=lines)


@app.route("/rechnungen/<int:invoice_id>/pdf")
@roles_required("admin", "buchhalter")
def rechnung_pdf(invoice_id: int):
    db = get_db()
    invoice = db.execute("SELECT r.*, a.auftragsnummer, a.bezeichnung, k.* FROM rechnungen r JOIN auftraege a ON a.id=r.auftrag_id JOIN kunden k ON k.id=a.kunde_id WHERE r.id=?", (invoice_id,)).fetchone()
    if not invoice:
        abort(404)
    lines = db.execute("SELECT * FROM rechnung_positionen WHERE rechnung_id=?", (invoice_id,)).fetchall()
    html = render_template("rechnung_druck.html", rechnung=invoice, positionen=lines)
    if HTML is None:
        return Response(html, mimetype="text/html")
    pdf = HTML(string=html, base_url=str(BASE_DIR)).write_pdf()
    return send_file(io.BytesIO(pdf), mimetype="application/pdf", as_attachment=True, download_name=f"{invoice['rechnungsnummer']}.pdf")


@app.route("/rechnungen/<int:invoice_id>/xml")
@roles_required("admin", "buchhalter")
def rechnung_xml(invoice_id: int):
    db = get_db()
    invoice = db.execute("SELECT r.*, a.auftragsnummer, a.bezeichnung, k.name AS kundenname, k.ust_id FROM rechnungen r JOIN auftraege a ON a.id=r.auftrag_id JOIN kunden k ON k.id=a.kunde_id WHERE r.id=?", (invoice_id,)).fetchone()
    if not invoice:
        abort(404)
    lines = db.execute("SELECT * FROM rechnung_positionen WHERE rechnung_id=?", (invoice_id,)).fetchall()
    root = ET.Element("KADBInvoice", {"version": "1.0"})
    for key in ("rechnungsnummer", "datum", "faellig_am", "auftragsnummer", "kundenname", "ust_id"):
        ET.SubElement(root, key).text = str(invoice[key] or "")
    totals = ET.SubElement(root, "Totals")
    for key in ("gesamtbetrag_netto", "mwst_satz", "gesamtbetrag_brutto"):
        ET.SubElement(totals, key).text = f"{float(invoice[key]):.2f}"
    positions = ET.SubElement(root, "Positions")
    for line in lines:
        item = ET.SubElement(positions, "Position")
        for key in ("bezeichnung", "menge", "einzelpreis_netto", "betrag_netto"):
            ET.SubElement(item, key).text = str(line[key])
    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return Response(data, mimetype="application/xml", headers={"Content-Disposition": f"attachment; filename={invoice['rechnungsnummer']}.xml"})


@app.route("/reports")
@login_required
def reports():
    return render_template("reports.html")


def report_rows(args: dict[str, str]) -> list[dict[str, Any]]:
    db = get_db()
    query = "SELECT z.*, a.auftragsnummer, a.bezeichnung, a.stundensatz, a.tagessatz, a.kilometersatz, k.name AS kundenname, m.name AS mitarbeitername FROM zeiteintraege z JOIN auftraege a ON a.id=z.auftrag_id JOIN kunden k ON k.id=a.kunde_id JOIN mitarbeiter m ON m.id=z.mitarbeiter_id WHERE z.ende_zeit IS NOT NULL"
    params: list[Any] = []
    if args.get("von"):
        query += " AND z.datum >= ?"; params.append(args["von"])
    if args.get("bis"):
        query += " AND z.datum <= ?"; params.append(args["bis"])
    if args.get("kunde_id"):
        query += " AND k.id = ?"; params.append(args["kunde_id"])
    if args.get("auftrag_id"):
        query += " AND a.id = ?"; params.append(args["auftrag_id"])
    if args.get("mitarbeiter_id"):
        query += " AND m.id = ?"; params.append(args["mitarbeiter_id"])
    rows = []
    for row in db.execute(query + " ORDER BY z.datum", params).fetchall():
        hours = time_hours(row)
        rows.append({"datum": row["datum"], "auftrag": row["auftragsnummer"], "kunde": row["kundenname"], "mitarbeiter": row["mitarbeitername"], "stunden": round(hours, 2), "kilometer": float(row["kilometer"]), "tage": float(row["tage"]), "netto": round(hours * row["stundensatz"] + row["tage"] * row["tagessatz"] + row["kilometer"] * row["kilometersatz"], 2)})
    return rows


@app.route("/reports/export.csv")
@login_required
def report_csv():
    rows = report_rows(request.args.to_dict())
    output = io.StringIO(); writer = csv.DictWriter(output, fieldnames=["datum", "auftrag", "kunde", "mitarbeiter", "stunden", "kilometer", "tage", "netto"]); writer.writeheader(); writer.writerows(rows)
    return Response(output.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=KADB-Report.csv"})


@app.route("/reports/export.xlsx")
@login_required
def report_xlsx():
    if Workbook is None:
        abort(503, description="Excel-Export benötigt openpyxl.")
    rows = report_rows(request.args.to_dict()); workbook = Workbook(); sheet = workbook.active; sheet.title = "Report"
    headers = ["Datum", "Auftrag", "Kunde", "Mitarbeiter", "Stunden", "Kilometer", "Tage", "Netto"]
    sheet.append(headers)
    for row in rows: sheet.append([row["datum"], row["auftrag"], row["kunde"], row["mitarbeiter"], row["stunden"], row["kilometer"], row["tage"], row["netto"]])
    stream = io.BytesIO(); workbook.save(stream); stream.seek(0)
    return send_file(stream, as_attachment=True, download_name="KADB-Report.xlsx", mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@app.route("/import-export", methods=["GET", "POST"])
@roles_required("admin")
def import_export():
    db = get_db(); tables = ["kunden", "auftraege", "mitarbeiter", "zeiteintraege", "rechnungen", "rechnung_positionen", "benutzer", "rollen", "audit_log"]
    if request.method == "POST":
        check_csrf()
        mode = request.form.get("mode")
        if mode == "save-path":
            path = request.form.get("path", "").strip()
            db.execute("INSERT INTO app_settings (schluessel, wert) VALUES ('excel_path', ?) ON CONFLICT(schluessel) DO UPDATE SET wert=excluded.wert", (path,)); db.commit(); flash("Voreinstellung gespeichert.", "success")
        elif mode == "import":
            if load_workbook is None: abort(503, description="Excel-Import benötigt openpyxl.")
            upload = request.files.get("file")
            if not upload or not upload.filename.lower().endswith((".xlsx", ".xlsm")): flash("Bitte eine Excel-Datei auswählen.", "danger")
            else:
                imported = 0; workbook = load_workbook(upload, read_only=True, data_only=True)
                allowed = set(tables)
                try:
                    for sheet in workbook.worksheets:
                        if sheet.title not in allowed: continue
                        values = list(sheet.values)
                        if not values: continue
                        headers = [str(v) for v in values[0] if v is not None]
                        valid = [h for h in headers if h in {r[1] for r in db.execute(f"PRAGMA table_info({sheet.title})") }]
                        if not valid: continue
                        placeholders = ",".join("?" for _ in valid)
                        for raw in values[1:]:
                            row = dict(zip(headers, raw))
                            data = [row.get(h) for h in valid]
                            cur = db.execute(f"INSERT OR IGNORE INTO {sheet.title} ({','.join(valid)}) VALUES ({placeholders})", data)
                            imported += cur.rowcount
                    audit("datenbank", "import", f"datensaetze={imported}"); db.commit(); flash(f"Import abgeschlossen: {imported} neue Datensätze.", "success")
                except sqlite3.Error as exc:
                    db.rollback(); flash(f"Import abgebrochen: {exc}", "danger")
    setting = db.execute("SELECT wert FROM app_settings WHERE schluessel='excel_path'").fetchone()
    return render_template("import_export.html", excel_path=setting["wert"] if setting else "", tables=tables)


@app.route("/export-datenbank.xlsx")
@roles_required("admin")
def export_database():
    if Workbook is None: abort(503, description="Excel-Export benötigt openpyxl.")
    db = get_db(); tables = ["kunden", "auftraege", "mitarbeiter", "zeiteintraege", "rechnungen", "rechnung_positionen", "benutzer", "rollen", "audit_log"]
    workbook = Workbook(); workbook.remove(workbook.active)
    for table in tables:
        sheet = workbook.create_sheet(table[:31]); rows = db.execute(f"SELECT * FROM {table}").fetchall(); columns = [d["name"] for d in db.execute(f"PRAGMA table_info({table})").fetchall()]; sheet.append(columns)
        for row in rows: sheet.append([row[column] for column in columns])
    stream = io.BytesIO(); workbook.save(stream); stream.seek(0)
    return send_file(stream, as_attachment=True, download_name="KADB-Datenbank.xlsx", mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@app.route("/admin/benutzer", methods=["GET", "POST"])
@roles_required("admin")
def benutzerverwaltung():
    db = get_db()
    if request.method == "POST":
        check_csrf()
        try:
            login_name = request.form["login"].strip(); password = request.form["password"]; role = request.form["rolle"]
            if len(login_name) < 3 or len(password) < 12: raise ValueError("Login/Passwort erfüllen nicht die Mindestlänge.")
            employee = db.execute("INSERT INTO mitarbeiter (name, email, rolle) VALUES (?, ?, ?) RETURNING id", (request.form.get("name", login_name).strip(), request.form.get("email", "").strip(), role)).fetchone()
            db.execute("INSERT INTO benutzer (login, passwort_hash, rolle_id, mitarbeiter_id) VALUES (?, ?, ?, ?)", (login_name, generate_password_hash(password), get_role_id(role), employee["id"]))
            audit("benutzer", "create", login_name); db.commit(); flash("Benutzer angelegt.", "success")
        except (ValueError, KeyError, sqlite3.IntegrityError) as exc: flash(f"Benutzer konnte nicht angelegt werden: {exc}", "danger")
    users = db.execute("SELECT b.*, r.name AS rollenname, m.name AS mitarbeitername FROM benutzer b JOIN rollen r ON r.id=b.rolle_id LEFT JOIN mitarbeiter m ON m.id=b.mitarbeiter_id ORDER BY b.login").fetchall()
    return render_template("benutzer.html", benutzer=users, roles=ROLE_NAMES)


@app.route("/admin/benutzer/<int:user_id>/api-token", methods=["POST"])
@roles_required("admin")
def api_token_erzeugen(user_id: int):
    check_csrf()
    token = secrets.token_urlsafe(32)
    digest = hashlib.sha256(token.encode()).hexdigest()
    db = get_db()
    user = db.execute("SELECT login FROM benutzer WHERE id=?", (user_id,)).fetchone()
    if not user:
        abort(404)
    db.execute("UPDATE benutzer SET api_token_hash=? WHERE id=?", (digest, user_id))
    audit("benutzer", "api_token_rotate", f"user_id={user_id}")
    db.commit()
    flash(f"Neuer API-Key für {user['login']} (nur jetzt sichtbar): {token}", "success")
    return redirect(url_for("benutzerverwaltung"))


@app.route("/admin/audit")
@roles_required("admin")
def audit_log():
    rows = get_db().execute("SELECT l.*, b.login FROM audit_log l LEFT JOIN benutzer b ON b.id=l.user_id ORDER BY l.datum DESC, l.id DESC LIMIT 500").fetchall()
    return render_template("audit.html", audit_log=rows)


@app.route("/api/v1/health")
def api_health():
    return jsonify({"status": "ok", "service": "KADB"})


def api_user() -> sqlite3.Row | None:
    key = request.headers.get("X-API-Key", "")
    if not key: return None
    # Tokens werden nie im Klartext gespeichert; zur Kompatibilität wird ein SHA-256-Digest verglichen.
    digest = hashlib.sha256(key.encode()).hexdigest()
    return get_db().execute("SELECT b.*, r.name AS rollenname FROM benutzer b JOIN rollen r ON r.id=b.rolle_id WHERE b.api_token_hash=? AND b.aktiv=1", (digest,)).fetchone()


@app.route("/api/v1/auftraege")
def api_orders():
    if not api_user(): return jsonify({"error": "API-Key erforderlich"}), 401
    rows = get_db().execute("SELECT a.id, a.auftragsnummer, a.bezeichnung, a.status, k.kundennummer, k.name AS kunde FROM auftraege a JOIN kunden k ON k.id=a.kunde_id ORDER BY a.auftragsnummer").fetchall()
    return jsonify([dict(row) for row in rows])


@app.route("/api/v1/zeiten", methods=["GET", "POST"])
def api_times():
    user = api_user()
    if not user:
        return jsonify({"error": "API-Key erforderlich"}), 401
    db = get_db()
    if request.method == "GET":
        rows = db.execute(
            "SELECT z.id, z.auftrag_id, z.mitarbeiter_id, z.datum, z.start_zeit, z.ende_zeit, "
            "z.pause_minuten, z.kilometer, z.tage, z.abrechnungsart, z.einsatzort, z.ist_reisezeit, z.stundenzettel_ausgeben, z.beschreibung, z.status, a.auftragsnummer "
            "FROM zeiteintraege z JOIN auftraege a ON a.id=z.auftrag_id "
            "WHERE z.mitarbeiter_id=? ORDER BY z.datum DESC, z.start_zeit DESC",
            (user["mitarbeiter_id"],),
        ).fetchall()
        return jsonify([dict(row) for row in rows])

    if not user["mitarbeiter_id"]:
        return jsonify({"error": "API-Benutzer benötigt eine Mitarbeiterzuordnung"}), 400
    payload = request.get_json(silent=True) or {}
    try:
        order_id = int(payload["auftrag_id"])
        start = parse_datetime(payload.get("start_zeit"))
        end = parse_datetime(payload.get("ende_zeit"))
        if not start:
            raise ValueError("start_zeit ist erforderlich")
        order = db.execute("SELECT status FROM auftraege WHERE id=?", (order_id,)).fetchone()
        if not order or order["status"] == "abgeschlossen":
            raise ValueError("Auftrag ist nicht aktiv")
        if end and datetime.fromisoformat(end) < datetime.fromisoformat(start):
            raise ValueError("ende_zeit muss nach start_zeit liegen")
        billing_type = str(payload.get("abrechnungsart", "stunden"))
        if billing_type not in BILLING_TYPES:
            raise ValueError("abrechnungsart ist ungültig")
        cur = db.execute(
            "INSERT INTO zeiteintraege (auftrag_id, mitarbeiter_id, datum, start_zeit, ende_zeit, einsatzort, pause_minuten, kilometer, tage, abrechnungsart, ist_reisezeit, stundenzettel_ausgeben, beschreibung) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                order_id,
                user["mitarbeiter_id"],
                payload.get("datum") or start[:10],
                start,
                end,
                str(payload.get("einsatzort", ""))[:500],
                positive_money(payload.get("pause_minuten", 0)),
                positive_money(payload.get("kilometer", 0)),
                positive_money(payload.get("tage", 0)),
                billing_type,
                1 if payload.get("ist_reisezeit", False) else 0,
                1 if payload.get("stundenzettel_ausgeben", True) else 0,
                str(payload.get("beschreibung", ""))[:2000],
            ),
        )
        audit("zeiteintraege", "api_create", f"id={cur.lastrowid}", user_id=user["id"])
        db.commit()
        return jsonify({"id": cur.lastrowid, "status": "eingereicht"}), 201
    except (KeyError, TypeError, ValueError) as exc:
        return jsonify({"error": str(exc)}), 400


@app.errorhandler(403)
def forbidden(_error):
    return render_template("error.html", code=403, message="Zugriff verweigert."), 403


@app.errorhandler(404)
def not_found(_error):
    return render_template("error.html", code=404, message="Die angeforderte Seite wurde nicht gefunden."), 404


@app.errorhandler(413)
def too_large(_error):
    return render_template("error.html", code=413, message="Die Datei ist zu groß."), 413


if __name__ == "__main__":
    init_database()
    app.run(host=os.environ.get("KADB_HOST", "127.0.0.1"), port=int(os.environ.get("KADB_PORT", "5000")), debug=os.environ.get("KADB_DEBUG", "0") == "1")
