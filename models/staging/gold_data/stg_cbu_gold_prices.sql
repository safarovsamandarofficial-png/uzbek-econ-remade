{{
    config(
        materialized='view'
    )
}}


with source as (
    select * from {{ source('cbu_raw', 'raw_gold') }}
),

cleaned as (
    select
        source,
        source_url,
        fetched_at,
        
        -- Convert DD.MM.YYYY to standard YYYY-MM-DD date 
        -- (Syntax compatible with PostgreSQL / DuckDB / Snowflake)
        CASE 
            WHEN TRIM(table_date_raw) ~ '^\d{2}[-/.]\d{2}[-/.]\d{4}$' 
            THEN TO_DATE(TRIM(table_date_raw), 'DD/MM/YYYY')
            ELSE NULL 
        END AS updated_date,


        -- Extract numeric digits from weight_raw and cast to smallint
        cast(regexp_replace(weight_raw, '[^0-9]', '', 'g') as smallint) as weight_in_grams,

        column_header_raw,

        -- Strip ' uzs' / text and cast value to decimal
        cast(regexp_replace(value_raw, '[^0-9]', '', 'g') as decimal(18, 2)) as price_value,

        raw_json

    from source
),

final as (
    select
        c.source,
        c.source_url,
        c.fetched_at,
        c.updated_date,
        c.weight_in_grams,
        cat.price_type_id,
        cat.price_type_code,
        c.price_value,
        c.raw_json,
        
        -- Generate a unique surrogate key for downstream testing and joins
        md5(
            cast(c.updated_date as varchar) || '-' || 
            cast(c.weight_in_grams as varchar) || '-' || 
            cast(cat.price_type_id as varchar)
        ) as gold_price_id

    from cleaned c
    left join {{ ref('gold_price_categories') }} cat
        on c.column_header_raw = cat.column_header_raw
)

select * from final