import os
import sqlite3
import pandas as pd
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from pipeline import DOSSIER, CHEMIN_DB_FINALE


# Lecture du token dans le fichier .env (il n'est jamais écrit dans le code)
load_dotenv(DOSSIER / ".env")
API_TOKEN = os.getenv("API_TOKEN")
if not API_TOKEN:
    raise SystemExit("API_TOKEN introuvable: créer le fichier .env (voir README)")


app = Flask(__name__)
app.json.ensure_ascii = False
app.json.sort_keys = False

@app.route("/health", methods=["GET"])
def health():
    """Indique si l'API fonctionne et si la base finale est disponible."""
    if CHEMIN_DB_FINALE.exists():
        return jsonify({"status": "ok"}), 200
    else:
        return jsonify({"status": "erreur", "message": "base finale introuvable, lancer pipeline.py"}), 503


@app.route("/sales-by-country", methods=["GET"])
def sales_by_country():
    """Renvoie les ventes agrégées par pays. Nécessite le token dans l'en-tête Authorization."""
    # Authentification: le token doit être envoyé sous la forme de "Bearer <token>"
    if request.headers.get("Authorization") != f"Bearer {API_TOKEN}":
        return jsonify({"status": "erreur", "message": "token manquant ou invalide"}), 401
    # Base finale disponible ?
    if not CHEMIN_DB_FINALE.exists():
        return jsonify({"status": "erreur", "message": "base finale introuvable, lancer pipeline.py"}), 503
    # Lecture de la table sales_by_country dans la base finale
    conn = sqlite3.connect(CHEMIN_DB_FINALE)
    ventes_pays = pd.read_sql("SELECT * FROM sales_by_country ORDER BY total_revenue_eur DESC", conn)
    conn.close()
    return jsonify(ventes_pays.to_dict(orient="records")), 200


@app.route("/sales-by-country/<country_code>", methods=["GET"])
def sales_country_code(country_code):
    """Renvoie les ventes agrégées d'un seul pays. Nécessite le token dans l'en-tête Authorization."""
    # Authentification: même contrôle que /sales-by-country
    if request.headers.get("Authorization") != f"Bearer {API_TOKEN}":
        return jsonify({"status": "erreur", "message": "token manquant ou invalide"}), 401
    # Base finale disponible?
    if not CHEMIN_DB_FINALE.exists():
        return jsonify({"status": "erreur", "message": "base finale introuvable, lancer pipeline.py"}), 503
    # Lecture du pays demandé, avec une requête paramétrée (protège contre l'injection SQL)
    conn = sqlite3.connect(CHEMIN_DB_FINALE)
    ventes_country_code = pd.read_sql("SELECT * FROM sales_by_country WHERE country_code = ?", conn, params=[country_code.upper()])
    conn.close()
    if ventes_country_code.empty:
        return jsonify({"status": "erreur", "message": f"Pays {country_code.upper()} introuvable"}), 404
    else:
        return jsonify(ventes_country_code.to_dict(orient="records")[0]), 200


if __name__ == "__main__":
    app.run(debug=False, port=5001)

