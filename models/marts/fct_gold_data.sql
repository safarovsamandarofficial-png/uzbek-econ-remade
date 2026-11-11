{{ config(
    materialized='table'
) }}

with gold_intermediate as (

    select * from {{ ref('int_gold_per_gram') }}

)

select
    -- Keys & audit metadata
    md5(record_uid || '|' || scraped_at::text)  as gold_record_id,
    scraped_at,
    page_updated_at,
    effective_date,

    -- Attributes
    price_type,                                  -- selling | buyback_intact | buyback_damaged
    column_header_cleaned as price_column_label,  -- cleaned table column header the price came from
    weight_grams,

    -- Financial metrics
    price_amount,
    price_per_gram,
    currency_code,

    -- Source linkage
    source_url

from gold_intermediate
order by effective_date desc, weight_grams asc