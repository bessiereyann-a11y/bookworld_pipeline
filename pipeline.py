import pandas as pd
import sqlite3
import os
import requests
from bs4 import BeautifulSoup
from pathlib import Path

DOSSIER = Path(__file__).parent

CHEMIN_CSV = DOSSIER / "data" / "sales_raw.csv"
CHEMIN_DB = DOSSIER / "data" / "bookworld_reference.db"
CHEMIN_CATALOGUE = "https://books.toscrape.com"
CHEMIN_API = "https://api.frankfurter.dev/v2/rates"
CHEMIN_DB_FINALE = DOSSIER / "data" / "bookworld_final.db"
CHEMIN_SCHEMA = DOSSIER / "schema_final.sql"


def extraire_csv(chemin):
    """ Lit le fichier de ventes sales_raw et renvoie un dataframe, ou None si le fichier est introuvable"""
    try:
        # order_date lue directement en date, utile pour demander à l'API les taux de la période
        sales_raw = pd.read_csv(chemin, parse_dates=["order_date"])
        return sales_raw
    except FileNotFoundError:
        print(f"Lecture impossible : le fichier {chemin} est introuvable")
        return None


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
        return None

def extraire_taux_change(url, dates):
    """Interroge l'API Frankfurter pour obtenir le taux de change GBP vers EUR.
       Renvoie un dataframe avec la date et le taux de chaque jour sur la période des ventes.
       None si l'API est injoignable ou répond avec une erreur."""
    try:
        date_debut = dates.min().strftime("%Y-%m-%d")
        date_fin = dates.max().strftime("%Y-%m-%d")
        reponse = requests.get(url, params={"from": date_debut, "to": date_fin, "base": "gbp", "quotes": "eur"},  timeout=10)
        if reponse.status_code == 200:
            data = reponse.json()
            data = pd.DataFrame(data)
            data["date"] = pd.to_datetime(data["date"])
            taux_gbp_eur = data[["date", "rate"]]
            return taux_gbp_eur
        else:
            print(f"Connexion API impossible : l'API {url} a répondu avec le code HTTP {reponse.status_code}")
            return None
    except requests.exceptions.RequestException as erreur:
        print(f"Connexion API impossible : l'API {url} est injoignable ({erreur})")
        return None

def transformer_ventes(ventes, catalogue, pays, pays_inactifs, taux_gbp_eur):
    """Nettoie et enrichit les ventes puis calcule le revenu au taux le jour de chaque vente en GBP puis EUR.
       Renvoie les ventes détaillées."""
    # RGPD: suppression des noms et prénoms inutiles pour l'analyse
    ventes = ventes.drop(columns=["customer_first_name","customer_last_name"])
    # Enrichissement: prix de chaque livre via le titre
    ventes = pd.merge(ventes, catalogue, left_on="book_name", right_on="titre", how="left")
    ventes = ventes.drop(columns="titre")
    # Signalement: ventes écartées dont le livre n'a pas de prix dans le catalogue.
    ventes_sans_prix = ventes["prix_gbp"].isna().sum()
    ventes = ventes[ventes["prix_gbp"].notna()]
    print(f"Nombre de ventes sans prix écartées: {ventes_sans_prix}")
    # Enrichissement : nom du pays via country_code
    ventes = pd.merge(ventes, pays, on="country_code", how="left")
    # Signalement ventes dont le pays est absent de la base de référence, puis nommé "À déterminer"
    ventes_pays_absent = ventes["country_name"].isna().sum()
    print(f"{ventes_pays_absent} ventes ont un pays absent de la base de référence, nom remplacé par 'À déterminer'")
    ventes["country_name"] = ventes["country_name"].fillna("À déterminer")
    # Signalement : ventes dans des pays inactifs (elles sont conservées)
    ventes_inactives = ventes["country_code"].isin(pays_inactifs["country_code"]).sum()
    print(f"{ventes_inactives} ventes dans des pays inactifs, conservées")
    # Enrichissement: On fusionne les ventes avec le taux de change du jour de la vente
    ventes = pd.merge(ventes, taux_gbp_eur, left_on="order_date", right_on="date", how="left")
    ventes = ventes.drop(columns="date")
    # Signalement: ventes écartées car la date n'a pas de taux de change
    ventes_sans_taux = ventes["rate"].isna().sum()
    ventes = ventes[ventes["rate"].notna()].copy()
    print(f"Ventes écartées, le taux de change n'a pas pu être récupéré: {ventes_sans_taux}")
    # Calcul du revenu de chaque vente en GBP, puis en EUR
    ventes["revenue_gbp"] = ventes["prix_gbp"] * ventes["quantity"] * (1 - ventes["discount_rate"])
    ventes["revenue_eur"] = ventes["revenue_gbp"] * ventes["rate"]
    ventes["revenue_gbp"] = ventes["revenue_gbp"].round(2)
    ventes["revenue_eur"] = ventes["revenue_eur"].round(2)
    return ventes


def agreger_par_pays(ventes):
    """Agrège les ventes détaillées par pays.
       Renvoie le DataFrame sales_by_country."""
    # Agrégation par pays : nombre de commandes, quantité et revenus
    sales_by_country = ventes.groupby(["country_code", "country_name"]).agg(
        total_orders=("order_id", "nunique"),
        total_quantity=("quantity", "sum"),
        total_revenue_gbp=("revenue_gbp", "sum"),
        total_revenue_eur=("revenue_eur", "sum")).reset_index().round(2)
    sales_by_country = sales_by_country.sort_values("total_revenue_eur", ascending=False, ignore_index=True)
    return sales_by_country


def charger_base_finale(ventes, catalogue, sales_by_country, chemin_db, chemin_schema):
    """Crée la base finale avec schema_final.sql puis y écrit les 4 tables."""
    # table pays construite à partir des ventes, pour que chaque vente ait son pays (NL compris)
    pays = ventes[["country_code", "country_name"]].drop_duplicates()
    # colonnes de la table ventes, identiques à schema_final.sql
    ventes_finale = ventes[[
        "order_id",
        "order_date",
        "book_name",
        "country_code",
        "channel_code",
        "quantity",
        "discount_rate",
        "revenue_gbp",
        "rate",
        "revenue_eur"]].copy()
    ventes_finale["order_date"] = ventes_finale["order_date"].dt.strftime("%Y-%m-%d")
    conn = sqlite3.connect(chemin_db)
    # SQLite ne vérifie les clés étrangères que si on l'active à chaque connexion
    conn.execute("PRAGMA foreign_keys = ON")
    # création des tables vides à partir de schema_final.sql
    with open(chemin_schema, encoding="utf-8") as fichier:
        conn.executescript(fichier.read())
    # Écriture des tables: d'abord pays et catalogue, vers lesquelles les autres pointent
    pays.to_sql("pays", conn, if_exists="append", index=False)
    catalogue.to_sql("catalogue", conn, if_exists="append", index=False)
    ventes_finale.to_sql("ventes", conn, if_exists="append", index=False)
    sales_by_country.to_sql("sales_by_country", conn, if_exists="append", index=False)
    conn.close()


def run_pipeline():
    """Point d'entrée du pipeline : lance les extractions dans l'ordre (CSV, SQLite, scraping, API),
       puis la transformation des ventes et l'agrégation par pays puis écrit la base finale (bookworld_final.db).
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

    taux_gbp_eur = extraire_taux_change(CHEMIN_API, ventes["order_date"])
    if taux_gbp_eur is None:
        print("Pipeline arrêté: le taux de change n'a pas pu être récupéré")
        return
    print(f"API requêtée: {len(taux_gbp_eur)} taux GBP vers EUR récupérés")

    ventes = transformer_ventes(ventes, catalogue, donnee_reference["pays"], donnee_reference["pays_inactifs"], taux_gbp_eur)
    print(f"ventes transformées: {ventes.shape[0]} lignes, {ventes.shape[1]} colonnes")

    sales_by_country = agreger_par_pays(ventes)
    print("sales_by_country:")
    print(sales_by_country)

    charger_base_finale(ventes, catalogue, sales_by_country, CHEMIN_DB_FINALE, CHEMIN_SCHEMA)
    print(f"base finale créée: {CHEMIN_DB_FINALE}")


if __name__ == "__main__":
    run_pipeline()

