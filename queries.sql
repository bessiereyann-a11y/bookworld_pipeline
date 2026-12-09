-- Requêtes SQL utilisées par pipeline.py sur bookworld_reference.db

-- Enrichissement : nom de chaque pays
SELECT country_code, country_name
FROM countries;

-- Filtre : pays inactifs, pour signaler les ventes concernées
SELECT country_code
FROM countries
WHERE is_active = 0;

-- Requêtes SQL utilisées par api.py sur bookworld_final.db

-- /sales-by-country : ventes agrégées de tous les pays, triées par revenu en euros
SELECT *
FROM sales_by_country
ORDER BY total_revenue_eur DESC;

-- /sales-by-country/<country_code> : ventes agrégées d'un seul pays (requête paramétrée)
SELECT *
FROM sales_by_country
WHERE country_code = ?;
