-- Requêtes SQL utilisées par pipeline.py sur bookworld_reference.db

-- Enrichissement : nom de chaque pays
SELECT country_code, country_name
FROM countries;

-- Filtre : pays inactifs, pour signaler les ventes concernées
SELECT country_code
FROM countries
WHERE is_active = 0;
