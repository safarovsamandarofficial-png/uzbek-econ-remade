with source as (
    select * from {{ source('stg_cbu_gold_prices', 'raw_gold') }}
),

cleaned as (
    select
        source,
        source_url,
        fetched_at,
        
        -- Convert DD.MM.YYYY to standard YYYY-MM-DD date 
        -- (Syntax compatible with PostgreSQL / DuckDB / Snowflake)
        try_cast(
            substr(table_date_raw, 7, 4) || '-' || 
            substr(table_date_raw, 4, 2) || '-' || 
            substr(table_date_raw, 1, 2) 
            as date
        ) as updated_date,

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
        {{ dbt_utils.generate_surrogate_key([
            'c.updated_date', 
            'c.weight_in_grams', 
            'cat.price_type_id'
        ]) }} as gold_price_id

    from cleaned c
    left join {{ ref('gold_price_categories') }} cat
        on c.column_header_raw = cat.column_header_raw
)

select * from final