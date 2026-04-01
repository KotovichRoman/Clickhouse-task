{{
    config(
        materialized='table',
        engine='MergeTree()',
        unique_key='id'
    )
}}

SELECT * FROM {{ ref('review') }}