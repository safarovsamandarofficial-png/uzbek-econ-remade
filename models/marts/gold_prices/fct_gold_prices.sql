{{
    config(
        materialized='incremental',
        unique_key=['published_date', 'weight_in_grams'],
        incremental_strategy='delete+insert'
    )
}}

with int_gold as (
    select * from {{ ref('int_gold_prices') }}
),

final as (
    select
        -- Generate a clean primary key for the mart table
        gold_price_id

        -- Rename columns to match final business naming conventions
        updated_date as published_date,
        source,
        weight_in_grams,

        -- Prices
        selling_price,
        buyback_intact_price,
        buyback_damaged_price,

        -- Unit economics
        selling_price_per_gram,
        buyback_intact_per_gram,
        buyback_damaged_per_gram,

        -- Spreads / Margins
        spread_intact_uzs,
        spread_damaged_uzs,

        -- Calculate percentage spread for easier relative comparison
        round((spread_intact_uzs / selling_price) * 100, 2) as spread_intact_pct

    from int_gold
)

select * from final

{% if is_incremental() %}
    -- Only fetch new/updated records based on the published date
    -- (Adjust this filter depending on your pipeline's backfill/run frequency)
    where updated_date >= (select max(published_date) from {{ this }})
{% endif %}