{{
    config(
        materialized='incremental',
        unique_key=['rate_date', 'currency_code'],
        incremental_strategy='delete+insert'
    )
}}

with intermediate as (
    select * from {{ ref('int_rate_per_unit') }}
),

cleaned as (
    select
        -- Dimensions
        validated_date as rate_date,
        ccy as currency_code,
        code as currency_numeric_code,
        
        -- Localized Currency Names
        ccynm_en as currency_name_en,
        ccynm_ru as currency_name_ru,
        ccynm_uz as currency_name_uz,
        ccynm_uzc as currency_name_uzc,
        
        -- Source Metadata
        source,
        source_url,

        -- Measures / Financial Metrics
        nominal,
        rate,
        rate_per_nominal,
        diff as rate_difference,

        -- Audit / Meta columns
        fetched_at as loaded_at

    from intermediate
    where validated_date is not null
      and ccy is not null
)

select * from cleaned

{% if is_incremental() %}
    -- Only pull new or updated rates if running incrementally
    where rate_date >= (select max(rate_date) from {{ this }})
{% endif %}