{{
    config(
        materialized='table',
        engine='MergeTree()',
    )
}}

WITH car_ratings AS (
    SELECT 
        car_id,
        AVG(score) AS average_rating
    FROM {{ ref('review') }}
    GROUP BY car_id
)

SELECT 
    c.brand,
    c.model,
    ROUND(COALESCE(cr.average_rating, 0), 2) AS average_rating
FROM {{ ref('car') }} c
LEFT JOIN car_ratings cr ON c.id = cr.car_id
ORDER BY c.brand, c.model