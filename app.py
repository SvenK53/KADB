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

    # Tabelle für Kunden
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

    # Vorhandene Spalten der Kundentabelle prüfen
    vorhandene_spalten = connection.execute(
        "PRAGMA table_info(kunden)"
    ).fetchall()

    spaltennamen = [
        spalte["name"] for spalte in vorhandene_spalten
    ]

    # Fehlende Kundenspalten bei älteren Datenbanken ergänzen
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
            """
            ALTER TABLE kunden
            ADD COLUMN steuersatz REAL DEFAULT 19.0
            """
        )

    # Bestehende Kunden mit einer Kundennummer versehen
    connection.execute(
        """
        UPDATE kunden
        SET kundennummer = 'K-' || printf('%05d', id)
        WHERE kundennummer IS NULL OR kundennummer = ''
        """
    )

    # Bestehende Kunden mit dem Standardsatz 19 % versehen
    connection.execute(
        """
        UPDATE kunden
        SET steuersatz = 19.0
        WHERE steuersatz IS NULL
        """
    )

    # Tabelle für Aufträge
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
            tagessatz REAL NOT NULL DEFAULT 0.0,
            kilometersatz REAL NOT NULL DEFAULT 0.0,
            materialwert REAL NOT NULL DEFAULT 0.0,
            FOREIGN KEY (kunde_id) REFERENCES kunden (id)
        )
        """
    )

    # Vorhandene Spalten der Auftragstabelle prüfen
    vorhandene_auftrags_spalten = connection.execute(
        "PRAGMA table_info(auftraege)"
    ).fetchall()

    auftrags_spaltennamen = [
        spalte["name"]
        for spalte in vorhandene_auftrags_spalten
    ]

    # Tagessatz bei bereits vorhandenen Datenbanken ergänzen
    if "tagessatz" not in auftrags_spaltennamen:
        connection.execute(
            """
            ALTER TABLE auftraege
            ADD COLUMN tagessatz REAL NOT NULL DEFAULT 0.0
            """
        )

    connection.commit()
    connection.close()


@app.route("/")
def startseite():
    return redirect(url_for("kunden"))


# -------------------------------------------------
# Kundenverwaltung
# -------------------------------------------------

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

    return render_template(
        "kunden.html",
        kunden=kunden_liste,
    )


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

    return render_template(
        "kunde_detail.html",
        kunde=kunde,
    )


@app.route(
    "/kunden/<int:kunde_id>/bearbeiten",
    methods=["GET", "POST"],
)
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

        return redirect(
            url_for("kunde_detail", kunde_id=kunde_id)
        )

    connection.close()

    return render_template(
        "kunde_bearbeiten.html",
        kunde=kunde,
    )


@app.route(
    "/kunden/<int:kunde_id>/loeschen",
    methods=["POST"],
)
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


# -------------------------------------------------
# Auftragsverwaltung
# -------------------------------------------------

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
            auftraege.tagessatz,
            auftraege.kilometersatz,
            auftraege.materialwert,
            kunden.name AS kundenname
        FROM auftraege
        JOIN kunden
            ON kunden.id = auftraege.kunde_id
        ORDER BY auftraege.auftragsnummer
        """
    ).fetchall()

    connection.close()

    return render_template(
        "auftraege.html",
        auftraege=auftrags_liste,
    )


@app.route(
    "/auftraege/neu",
    methods=["GET", "POST"],
)
def neuer_auftrag():
    connection = get_db_connection()

    kunden_liste = connection.execute(
        """
        SELECT
            id,
            kundennummer,
            name
        FROM kunden
        ORDER BY name
        """
    ).fetchall()

    if request.method == "POST":
        auftragsnummer = request.form[
            "auftragsnummer"
        ].strip()

        kunde_id = request.form["kunde_id"]

        kundenbestellnummer = request.form[
            "kundenbestellnummer"
        ].strip()

        ansprechpartner = request.form[
            "ansprechpartner"
        ].strip()

        bezeichnung = request.form[
            "bezeichnung"
        ].strip()

        beschreibung = request.form[
            "beschreibung"
        ].strip()

        start_datum = request.form["start_datum"]
        ende_datum = request.form["ende_datum"]
        status = request.form["status"]

        stundensatz = float(
            request.form["stundensatz"]
        )

        tagessatz = float(
            request.form["tagessatz"]
        )

        kilometersatz = float(
            request.form["kilometersatz"]
        )

        materialwert = float(
            request.form["materialwert"]
        )

        if not auftragsnummer:
            connection.close()
            return (
                "Die Auftragsnummer ist ein Pflichtfeld.",
                400,
            )

        if not kunde_id:
            connection.close()
            return (
                "Ein Kunde muss ausgewählt werden.",
                400,
            )

        if not bezeichnung:
            connection.close()
            return (
                "Die Bezeichnung ist ein Pflichtfeld.",
                400,
            )

        try:
            connection.execute(
                """
                INSERT INTO auftraege (
                    auftragsnummer,
                    kunde_id,
                    kundenbestellnummer,
                    ansprechpartner,
                    bezeichnung,
                    beschreibung,
                    start_datum,
                    ende_datum,
                    status,
                    stundensatz,
                    tagessatz,
                    kilometersatz,
                    materialwert
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    auftragsnummer,
                    kunde_id,
                    kundenbestellnummer,
                    ansprechpartner,
                    bezeichnung,
                    beschreibung,
                    start_datum,
                    ende_datum,
                    status,
                    stundensatz,
                    tagessatz,
                    kilometersatz,
                    materialwert,
                ),
            )

            connection.commit()

        except sqlite3.IntegrityError:
            connection.close()

            return (
                "Die Auftragsnummer existiert bereits. "
                "Bitte eine andere Nummer verwenden."
            ), 400

        connection.close()

        return redirect(url_for("auftraege"))

    connection.close()

    return render_template(
        "auftrag_neu.html",
        kunden=kunden_liste,
    )
@app.route("/auftraege/<int:auftrag_id>")
def auftrag_detail(auftrag_id):
    connection = get_db_connection()

    auftrag = connection.execute(
        """
        SELECT
            auftraege.id,
            auftraege.auftragsnummer,
            auftraege.kundenbestellnummer,
            auftraege.ansprechpartner,
            auftraege.bezeichnung,
            auftraege.beschreibung,
            auftraege.start_datum,
            auftraege.ende_datum,
            auftraege.status,
            auftraege.stundensatz,
            auftraege.tagessatz,
            auftraege.kilometersatz,
            auftraege.materialwert,
            kunden.name AS kundenname,
            kunden.kundennummer
        FROM auftraege
        JOIN kunden
            ON kunden.id = auftraege.kunde_id
        WHERE auftraege.id = ?
        """,
        (auftrag_id,),
    ).fetchone()

    connection.close()

    if auftrag is None:
        return "Auftrag nicht gefunden.", 404

    return render_template(
        "auftrag_detail.html",
        auftrag=auftrag,
    )


if __name__ == "__main__":
    init_database()
    app.run(debug=True)