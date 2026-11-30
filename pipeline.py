import pandas as pd
import sqlite3
import os

CHEMIN_CSV = "data/sales_raw.csv"
CHEMIN_DB = "data/bookworld_reference.db"

def extraire_csv(chemin):
    try:
        sales_raw = pd.read_csv(chemin)
        return sales_raw
    except FileNotFoundError:
        print(f"FileNotFoundError, verifiez le chemin: {chemin}")


def extraire_sqlite(chemin):
    if not os.path.exists(chemin):
        print(f"verifiez le chemin: {chemin}")
        return None
    conn = sqlite3.connect(chemin)
    category_rules = pd.read_sql("SELECT * FROM category_rules", conn)
    channels = pd.read_sql("SELECT * FROM channels", conn)
    countries = pd.read_sql("SELECT * FROM countries", conn)
    conn.close()
    return {"category_rules": category_rules, "channels": channels, "countries": countries}



def run_pipeline():
    df = extraire_csv(CHEMIN_CSV)
    if df is None:
        print("pipeline arrêté: fichier pour lancer la fonction extraire_csv() non trouvé")
        return
    print(f"csv lu: {df.shape[0]} lignes, {df.shape[1]} colonnes.")
    donnee_reference = extraire_sqlite(CHEMIN_DB)
    if donnee_reference is None:
        print("pipeline arrêté: fichier pour lancer la fonction extraire_sqlite() non trouvé")
        return
    print(f"base de référence lue: {len(donnee_reference)} tables, {list(donnee_reference.keys())}")

if __name__ == "__main__" :
    run_pipeline()

