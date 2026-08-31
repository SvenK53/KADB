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
            telefon TEXT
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
        SELECT id, name, ansprechpartner, email, telefon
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
        ansprechpartner = request.form["ansprechpartner"].strip()
        email = request.form["email"].strip()
        telefon = request.form["telefon"].strip()

        if not name:
            return "Der Firmenname ist ein Pflichtfeld.", 400

        connection = get_db_connection()
        connection.execute(
            """
            INSERT INTO kunden (name, ansprechpartner, email, telefon)
            VALUES (?, ?, ?, ?)
            """,
            (name, ansprechpartner, email, telefon),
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
        SELECT id, name, ansprechpartner, email, telefon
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
        SELECT id, name, ansprechpartner, email, telefon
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
        ansprechpartner = request.form["ansprechpartner"].strip()
        email = request.form["email"].strip()
        telefon = request.form["telefon"].strip()

        if not name:
            connection.close()
            return "Der Firmenname ist ein Pflichtfeld.", 400

        connection.execute(
            """
            UPDATE kunden
            SET name = ?, ansprechpartner = ?, email = ?, telefon = ?
            WHERE id = ?
            """,
            (name, ansprechpartner, email, telefon, kunde_id),
        )
        connection.commit()
        connection.close()

        return redirect(url_for("kunde_detail", kunde_id=kunde_id))

    connection.close()
    return render_template("kunde_bearbeiten.html", kunde=kunde)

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


if __name__ == "__main__":
    init_database()
    app.run(debug=True)
