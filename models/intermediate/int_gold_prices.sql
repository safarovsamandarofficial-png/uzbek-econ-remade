{{
    config(
        materialized='view'
    )
}}


with staged as (
    select * from {{ ref('stg_cbu_gold_prices') }}
),

pivoted as (
    select
        updated_date,
        source,
        weight_in_grams,
        
        -- Pivot price categories into columns
        max(case when price_type_code = 'selling' then price_value end) as selling_price,
        max(case when price_type_code = 'buyback_intact' then price_value end) as buyback_intact_price,
        max(case when price_type_code = 'buyback_damaged' then price_value end) as buyback_damaged_price

    from staged
    group by 1, 2, 3
),

enriched as (
    select
        gold_price_id
        updated_date,
        source,
        weight_in_grams,
        selling_price,
        buyback_intact_price,
        buyback_damaged_price,

        -- Per-gram calculations for all price types
        round(selling_price / weight_in_grams, 2) as selling_price_per_gram,
        round(buyback_intact_price / weight_in_grams, 2) as buyback_intact_per_gram,
        round(buyback_damaged_price / weight_in_grams, 2) as buyback_damaged_per_gram,

        -- Calculate spreads (loss/cost compared to selling price)
        (selling_price - buyback_intact_price) as spread_intact_uzs,
        (selling_price - buyback_damaged_price) as spread_damaged_uzs

    from pivoted
)

select * from enriched