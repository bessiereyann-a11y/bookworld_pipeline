-- Supprime les tables si elles existent déjà.

DROP TABLE IF EXISTS ventes;
DROP TABLE IF EXISTS sales_by_country;
DROP TABLE IF EXISTS pays;
DROP TABLE IF EXISTS catalogue;


-- 1 pays par ligne

CREATE TABLE pays (
    country_code TEXT NOT NULL PRIMARY KEY,
    country_name TEXT NOT NULL
);

-- 1 titre par ligne avec son prix

CREATE TABLE catalogue (
    titre TEXT NOT NULL PRIMARY KEY,
    prix_gbp REAL NOT NULL
);

-- Ventes agrégées par pays

CREATE TABLE sales_by_country (
    country_code TEXT NOT NULL PRIMARY KEY,
    country_name TEXT NOT NULL,
    total_orders INTEGER NOT NULL,
    total_quantity INTEGER NOT NULL,
    total_revenue_gbp REAL NOT NULL,
    total_revenue_eur REAL NOT NULL,
    FOREIGN KEY (country_code) REFERENCES pays (country_code)
);

-- Chaque vente est représentée par un order_id unique

CREATE TABLE ventes (
    order_id TEXT NOT NULL PRIMARY KEY,
    order_date DATE NOT NULL,
    book_name TEXT NOT NULL,
    country_code TEXT NOT NULL,
    channel_code TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    discount_rate REAL NOT NULL,
    revenue_gbp REAL NOT NULL,
    -- Taux de change GBP vers EUR le jour de la vente
    rate REAL NOT NULL,
    revenue_eur REAL NOT NULL,
    FOREIGN KEY (country_code) REFERENCES pays (country_code),
    FOREIGN KEY (book_name) REFERENCES catalogue (titre)
);

