{{
    config(
        materialized='ephemeral'
    )
}}

with source as (
    select * from {{ ref('stg_exchange_rates') }}
),

featured as (
    select 
        source,
        source_url,
        code,
        fetched_at,
        ccy,
        ccynm_ru,
        ccynm_uz,
        ccynm_uzc,
        ccynm_en,
        nominal,
        rate,
        (rate / nominal) as rate_per_nominal,
        diff,
        
        validated_date
    from source
)

select * from featured
