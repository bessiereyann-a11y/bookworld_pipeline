import pandas as pd
import sqlite3
import os
import requests
from bs4 import BeautifulSoup


CHEMIN_CSV = "data/sales_raw.csv"
CHEMIN_DB = "data/bookworld_reference.db"
CHEMIN_CATALOGUE = "https://books.toscrape.com"
CHEMIN_API = "https://api.frankfurter.dev/v2/rate/gbp/eur"

def extraire_csv(chemin):
    """ Lit le fichier de ventes sales_raw et renvoie un dataframe, ou None si le fichier est introuvable"""
    try:
        sales_raw = pd.read_csv(chemin)
        return sales_raw
    except FileNotFoundError:
        print(f"Lecture impossible : le fichier {chemin} est introuvable")


def extraire_sqlite(chemin):
    """Lit les données de référence utiles dans la base SQLite (requêtes de queries.sql).
       Renvoie un dictionnaire {nom: DataFrame}, ou None si le fichier est introuvable."""
    # On vérifie avant de se connecter, car sqlite3.connect crée une base vide si le fichier n'existe pas
    if not os.path.exists(chemin):
        print(f"Lecture impossible : le fichier {chemin} est introuvable")
        return None
    conn = sqlite3.connect(chemin)
    # Enrichissement : nom de chaque pays
    pays = pd.read_sql("SELECT country_code, country_name FROM countries", conn)
    # Filtre : pays inactifs, pour signaler les ventes concernées
    pays_inactifs = pd.read_sql("SELECT country_code FROM countries WHERE is_active = 0", conn)
    conn.close()
    return {"pays": pays, "pays_inactifs": pays_inactifs}


def extraire_catalogue(url):
    """Scrape la 1re page de books.toscrape.com (titre et prix de chaque livre).
       Renvoie un DataFrame avec le prix en livres sterling (float), ou None si le site est injoignable ou répond avec une erreur."""
    try:
        reponse = requests.get(url, timeout=10)
        if reponse.status_code == 200:
            # requests devine ISO-8859-1 au lieu d'UTF-8 : on force le bon encodage
            reponse.encoding = "utf-8"
            soup = BeautifulSoup(reponse.text, "html.parser")
            liste_livre = soup.find_all("article", class_="product_pod")
            livres = []
            for livre in liste_livre:
                title = livre.find("h3").find("a")["title"]
                price = livre.find("p", class_="price_color").text
                livres.append({"titre": title, "prix_gbp": price})
            catalogue = pd.DataFrame(livres)
            # On enlève le symbole livre et on convertit le prix en nombre pour pouvoir le convertir en euros plus tard
            catalogue["prix_gbp"] = catalogue["prix_gbp"].str.replace("£","")
            catalogue["prix_gbp"] = catalogue["prix_gbp"].astype(float)
            return catalogue
        else:
            print(f"Scraping impossible : le site {url} a répondu avec le code HTTP {reponse.status_code}")
            return None
    except requests.exceptions.RequestException as erreur:
        print(f"Scraping impossible : le site {url} est injoignable ({erreur})")

def extraire_taux_change(url):
    """Interroge l'API Frankfurter pour obtenir le taux de change GBP vers EUR.
       Renvoie le taux (float), ou None si l'API est injoignable ou répond avec une erreur."""
    try:
        reponse = requests.get(url, timeout=10)
        if reponse.status_code == 200:
            data = reponse.json()
            taux = data["rate"]
            return taux
        else:
            print(f"Connexion API impossible : l'API {url} a répondu avec le code HTTP {reponse.status_code}")
            return None
    except requests.exceptions.RequestException as erreur:
        print(f"Connexion API impossible: l'API {url} est injoignable ({erreur})")

def run_pipeline():
    """Point d'entrée du pipeline : lance les extractions dans l'ordre (CSV, SQLite, scraping, API).
       S'arrête avec un message si une source ne peut pas être lue."""
    ventes = extraire_csv(CHEMIN_CSV)
    if ventes is None:
        print(f"Pipeline arrêté: lecture impossible, le fichier {CHEMIN_CSV} n'a pas pu être lu.")
        return
    print(f"csv lu: {ventes.shape[0]} lignes, {ventes.shape[1]} colonnes.")

    donnee_reference = extraire_sqlite(CHEMIN_DB)
    if donnee_reference is None:
        print(f"Pipeline arrêté: lecture impossible, le fichier {CHEMIN_DB} est introuvable")
        return
    print(f"base de référence lue: {len(donnee_reference['pays'])} pays, dont {len(donnee_reference['pays_inactifs'])} inactifs")

    catalogue = extraire_catalogue(CHEMIN_CATALOGUE)
    if catalogue is None:
        print("Pipeline arrêté: le catalogue n'a pas pu être récupéré")
        return
    print(f"catalogue scrapé: {len(catalogue)} livres, colonnes {list(catalogue.columns)}")

    taux_gbp_eur = extraire_taux_change(CHEMIN_API)
    if taux_gbp_eur is None:
        print("Pipeline arrêté: le taux de change n'a pas pu être récupéré")
        return
    print(f"API requêtée, taux de change GBP vers EUR: {taux_gbp_eur}")


if __name__ == "__main__" :
    run_pipeline()

