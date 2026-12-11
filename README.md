# BookWorld : pipeline de données et API

Projet final de la formation Data Analyst DataBird, pour le titre RNCP 37827 « Développeur en intelligence artificielle » (bloc RNCP37827BC01).

Le pipeline récupère les ventes de BookWorld depuis 4 sources (un fichier CSV, une base SQLite, un site web et une API de taux de change), les nettoie et les enrichit, puis les enregistre dans une base SQLite conforme au RGPD. Une API Flask, protégée par un token, met à disposition les ventes agrégées par pays.

## Fichiers du projet

| Fichier | Rôle |
|---|---|
| `pipeline.py` | Pipeline ETL : extraction des 4 sources, nettoyage et enrichissement des ventes, agrégation par pays, écriture de la base finale |
| `api.py` | API REST Flask qui lit la base finale |
| `queries.sql` | Requêtes SQL du projet : enrichissement et filtre sur la base de référence, lecture de la base finale par l'API |
| `schema_final.sql` | Création des 4 tables de la base finale |
| `exploration.ipynb` | Exploration des 4 sources, qui justifie les choix de nettoyage |
| `requirements.txt` | Bibliothèques Python à installer |
| `.env.example` | Modèle du fichier `.env` qui contient le token de l'API |
| `data/sales_raw.csv` | Source : les ventes brutes |
| `data/bookworld_reference.db` | Source : la base de référence (pays, canaux, catégories) |
| `docs/schema_sql.png`, `docs/schema.dbml` | Schéma de la base finale |

Les 2 autres sources sont lues en ligne : le catalogue sur [books.toscrape.com](https://books.toscrape.com) et les taux de change sur l'API [Frankfurter](https://frankfurter.dev).

La base finale `data/bookworld_final.db` n'est pas dans le dépôt : le pipeline la crée.

## Installation

Il faut Python 3.14 et une connexion internet (pour le scraping et l'API de taux).

```bash
git clone https://github.com/bessiereyann-a11y/bookworld_pipeline.git
cd bookworld_pipeline
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Sous Windows, l'environnement s'active avec `.venv\Scripts\activate`.

Selon l'installation, la commande s'appelle `python` ou `python3` : avant d'activer l'environnement, utiliser celle qui existe sur la machine.

## Exécuter le pipeline

```bash
python pipeline.py
```

Le pipeline affiche chaque étape (sources lues, contrôles, ventes transformées, table `sales_by_country`) et crée la base finale `data/bookworld_final.db`. Il s'arrête avec un message si une source ne peut pas être lue.

La base finale contient 4 tables : `catalogue`, `pays`, `ventes` et `sales_by_country`. Les noms et prénoms des clients ne sont pas conservés (RGPD).

## Lancer l'API

1. Créer le fichier `.env` avec un token généré au hasard :

```bash
python -c "import secrets; print('API_TOKEN=' + secrets.token_hex(16))" > .env
```

Le fichier `.env` est ignoré par git : le token n'est jamais publié.

2. Lancer le pipeline au moins une fois (l'API lit la base finale).

3. Lancer l'API :

```bash
python api.py
```

L'API répond sur `http://127.0.0.1:5001`. Elle refuse de démarrer si le fichier `.env` est absent.

## Utiliser le token

Les routes de ventes demandent le token dans l'en-tête `Authorization`, sous la forme `Bearer <token>`.

```bash
source .env
curl -H "Authorization: Bearer $API_TOKEN" http://127.0.0.1:5001/sales-by-country
```

`source .env` charge le token dans le terminal, ce qui évite de l'écrire dans la commande. Sans token, ou avec un mauvais token, l'API répond `401`.

## Routes de l'API

| Route | Token | Réponse | Codes |
|---|---|---|---|
| `GET /health` | non | État de l'API : `ok` si la base finale est disponible | 200, 503 |
| `GET /sales-by-country` | oui | Ventes agrégées de tous les pays, triées par revenu en euros | 200, 401, 503 |
| `GET /sales-by-country/<country_code>` | oui | Ventes agrégées d'un seul pays (exemple : `/sales-by-country/FR`) | 200, 401, 404, 503 |

- `200` : tout va bien
- `401` : token manquant ou invalide
- `404` : pays introuvable
- `503` : base finale introuvable, il faut lancer `pipeline.py`

## Exploration

Le notebook `exploration.ipynb` explore les 4 sources avant le nettoyage : valeurs manquantes, doublons, formats, et contrôles entre les sources (pays absents, pays inactifs, titres et dates sans correspondance). Ses conclusions justifient les choix du pipeline.

Les résultats sont enregistrés dans le notebook et visibles directement sur GitHub. Pour le relancer, installer Jupyter (`pip install notebook`) puis lancer `jupyter notebook exploration.ipynb`, ou l'ouvrir dans PyCharm ou VS Code.
