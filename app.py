import sqlite3
from pathlib import Path

from flask import Flask, redirect, render_template, request, url_for


app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "kadb.sqlite3"


def get_db_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def init_database():
    connection = get_db_connection()

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS kunden (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            ansprechpartner TEXT,
            email TEXT,
            telefon TEXT,
            kundennummer TEXT,
            ust_id TEXT,
            steuersatz REAL DEFAULT 19.0
        )
        """
    )

    vorhandene_spalten = connection.execute(
        "PRAGMA table_info(kunden)"
    ).fetchall()

    spaltennamen = [spalte["name"] for spalte in vorhandene_spalten]

    if "kundennummer" not in spaltennamen:
        connection.execute(
            "ALTER TABLE kunden ADD COLUMN kundennummer TEXT"
        )

    if "ust_id" not in spaltennamen:
        connection.execute(
            "ALTER TABLE kunden ADD COLUMN ust_id TEXT"
        )

    if "steuersatz" not in spaltennamen:
        connection.execute(
            "ALTER TABLE kunden ADD COLUMN steuersatz REAL DEFAULT 19.0"
        )

    connection.execute(
        """
        UPDATE kunden
        SET kundennummer = 'K-' || printf('%05d', id)
        WHERE kundennummer IS NULL OR kundennummer = ''
        """
    )

    connection.execute(
        """
        UPDATE kunden
        SET steuersatz = 19.0
        WHERE steuersatz IS NULL
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS auftraege (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            auftragsnummer TEXT NOT NULL UNIQUE,
            kunde_id INTEGER NOT NULL,
            kundenbestellnummer TEXT,
            ansprechpartner TEXT,
            bezeichnung TEXT NOT NULL,
            beschreibung TEXT,
            start_datum TEXT,
            ende_datum TEXT,
            status TEXT NOT NULL DEFAULT 'offen',
            stundensatz REAL NOT NULL DEFAULT 0.0,
            kilometersatz REAL NOT NULL DEFAULT 0.0,
            materialwert REAL NOT NULL DEFAULT 0.0,
            FOREIGN KEY (kunde_id) REFERENCES kunden (id)
        )
        """
    )

    connection.commit()
    connection.close()


@app.route("/")
def startseite():
    return redirect(url_for("kunden"))


@app.route("/kunden")
def kunden():
    connection = get_db_connection()

    kunden_liste = connection.execute(
        """
        SELECT
            id,
            name,
            kundennummer,
            ust_id,
            ansprechpartner,
            email,
            telefon,
            steuersatz
        FROM kunden
        ORDER BY name
        """
    ).fetchall()

    connection.close()

    return render_template("kunden.html", kunden=kunden_liste)


@app.route("/kunden/neu", methods=["GET", "POST"])
def neuer_kunde():
    if request.method == "POST":
        name = request.form["name"].strip()
        kundennummer = request.form["kundennummer"].strip()
        ust_id = request.form["ust_id"].strip()
        ansprechpartner = request.form["ansprechpartner"].strip()
        email = request.form["email"].strip()
        telefon = request.form["telefon"].strip()
        steuersatz = float(request.form["steuersatz"])

        if not name:
            return "Der Firmenname ist ein Pflichtfeld.", 400

        connection = get_db_connection()

        if not kundennummer:
            kundennummer = None

        connection.execute(
            """
            INSERT INTO kunden (
                name,
                kundennummer,
                ust_id,
                ansprechpartner,
                email,
                telefon,
                steuersatz
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                name,
                kundennummer,
                ust_id,
                ansprechpartner,
                email,
                telefon,
                steuersatz,
            ),
        )

        connection.commit()
        connection.close()

        return redirect(url_for("kunden"))

    return render_template("kunde_neu.html")


@app.route("/kunden/<int:kunde_id>")
def kunde_detail(kunde_id):
    connection = get_db_connection()

    kunde = connection.execute(
        """
        SELECT
            id,
            name,
            kundennummer,
            ust_id,
            ansprechpartner,
            email,
            telefon,
            steuersatz
        FROM kunden
        WHERE id = ?
        """,
        (kunde_id,),
    ).fetchone()

    connection.close()

    if kunde is None:
        return "Kunde nicht gefunden.", 404

    return render_template("kunde_detail.html", kunde=kunde)


@app.route("/kunden/<int:kunde_id>/bearbeiten", methods=["GET", "POST"])
def kunde_bearbeiten(kunde_id):
    connection = get_db_connection()

    kunde = connection.execute(
        """
        SELECT
            id,
            name,
            kundennummer,
            ust_id,
            ansprechpartner,
            email,
            telefon,
            steuersatz
        FROM kunden
        WHERE id = ?
        """,
        (kunde_id,),
    ).fetchone()

    if kunde is None:
        connection.close()
        return "Kunde nicht gefunden.", 404

    if request.method == "POST":
        name = request.form["name"].strip()
        kundennummer = request.form["kundennummer"].strip()
        ust_id = request.form["ust_id"].strip()
        ansprechpartner = request.form["ansprechpartner"].strip()
        email = request.form["email"].strip()
        telefon = request.form["telefon"].strip()
        steuersatz = float(request.form["steuersatz"])

        if not name:
            connection.close()
            return "Der Firmenname ist ein Pflichtfeld.", 400

        connection.execute(
            """
            UPDATE kunden
            SET
                name = ?,
                kundennummer = ?,
                ust_id = ?,
                ansprechpartner = ?,
                email = ?,
                telefon = ?,
                steuersatz = ?
            WHERE id = ?
            """,
            (
                name,
                kundennummer,
                ust_id,
                ansprechpartner,
                email,
                telefon,
                steuersatz,
                kunde_id,
            ),
        )

        connection.commit()
        connection.close()

        return redirect(url_for("kunde_detail", kunde_id=kunde_id))

    connection.close()

    return render_template(
        "kunde_bearbeiten.html",
        kunde=kunde,
    )


@app.route("/kunden/<int:kunde_id>/loeschen", methods=["POST"])
def kunde_loeschen(kunde_id):
    connection = get_db_connection()

    connection.execute(
        """
        DELETE FROM kunden
        WHERE id = ?
        """,
        (kunde_id,),
    )

    connection.commit()
    connection.close()

    return redirect(url_for("kunden"))

@app.route("/auftraege")
def auftraege():
    connection = get_db_connection()

    auftrags_liste = connection.execute(
        """
        SELECT
            auftraege.id,
            auftraege.auftragsnummer,
            auftraege.kundenbestellnummer,
            auftraege.ansprechpartner,
            auftraege.bezeichnung,
            auftraege.status,
            auftraege.stundensatz,
            auftraege.kilometersatz,
            auftraege.materialwert,
            kunden.name AS kundenname
        FROM auftraege
        JOIN kunden ON kunden.id = auftraege.kunde_id
        ORDER BY auftraege.auftragsnummer
        """
    ).fetchall()

    connection.close()

    return render_template(
        "auftraege.html",
        auftraege=auftrags_liste,
    )

if __name__ == "__main__":
    init_database()
    app.run(debug=True)