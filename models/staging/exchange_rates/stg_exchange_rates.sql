{{
    config(
        materialized='view'
    )
}}

with raw_source as (
    select * from {{ source('exchange_rates', 'raw_exchange') }}
),

staged as (
    select
        source,
        source_url,
        cast(code as varchar(5))                                                                as code,
        
        CASE
            WHEN ccy ~ '^[A-Z]{3}$'
            THEN upper(trim(cast(ccy as varchar(3))))
            ELSE NULL
        END                                                                                     as ccy,

        fetched_at,
        
        trim(cast(ccynm_ru as varchar(50)))                                                     as ccynm_ru,
        trim(cast(ccynm_uz as varchar(50)))                                                     as ccynm_uz,
        trim(cast(ccynm_uzc as varchar(50)))                                                    as ccynm_uzc,
        trim(cast(ccynm_en as varchar(50)))                                                     as ccynm_en,
        
        cast(nominal as smallint)                                                               as nominal,
        cast(rate as decimal(7,2))                                                              as rate,
        cast(diff as decimal(6,2))                                                              as diff,
        
        CASE 
            -- Check if it matches the exact format and round-trips successfully
            WHEN date ~ '^\d{2}\.\d{2}\.\d{4}$' AND 
                TO_CHAR(TO_DATE(date, 'DD.MM.YYYY'), 'DD.MM.YYYY') = date 
            THEN TO_DATE(date, 'DD.MM.YYYY')
            ELSE NULL -- Or handle invalid dates accordingly
        END                                                                                     as validated_date
    from raw_source

)

select * from staged

