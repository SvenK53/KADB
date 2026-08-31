from flask import Flask

app = Flask(__name__)


@app.route("/")
def startseite():
    return """
    <!doctype html>
    <html lang="de">
    <head>
        <meta charset="utf-8">
        <title>KADB</title>
    </head>
    <body>
        <h1>KADB</h1>
        <p>Die Anwendung läuft.</p>
    </body>
    </html>
    """


if __name__ == "__main__":
    app.run(debug=True)

