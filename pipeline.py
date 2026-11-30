import pandas as pd

CHEMIN_CSV = "data/sales_raw.csv"


def extraire_csv(chemin):
    try:
        sales_raw = pd.read_csv(chemin)
        return sales_raw

    except FileNotFoundError:
        print(f"FileNotFoundError, verifiez le chemin: {chemin}")


def run_pipeline():
    df = extraire_csv(CHEMIN_CSV)
    if df is None:
        print("pipeline arrêté: fichier pour lancer la fonction extraire_csv() non trouvé")
        return
    print(f"csv lu: {df.shape[0]} lignes, {df.shape[1]} colonnes.")

if __name__ == "__main__" :
    run_pipeline()

