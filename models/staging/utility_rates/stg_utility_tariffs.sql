{{ config(
    materialized='view'
) }}

with raw_source as (
    select * from {{ source('utilities_scraper', 'utility_tariffs') }}
),

renamed_and_cast as (
    select
        -- Identifiers
        cast(id as integer) as record_id,
        cast(source_url as varchar(512)) as source_url,
        cast(source_lang as varchar(10)) as source_lang,
        
        -- Timestamps
        cast(scraped_at as timestamptz) as scraped_at,
        cast(page_updated_date as date) as page_updated_date,
        
        -- Taxonomies
        lower(cast(utility_type as varchar(100))) as utility_type,
        cast(record_type as varchar(100)) as record_type,
        
        -- Text Contexts (Cleaned strings)
        trim(cast(section_raw as varchar(255))) as section_name,
        trim(cast(table_name_raw as varchar(255))) as table_name,
        trim(cast(consumer_category_raw as varchar(512))) as consumer_category,
        trim(cast(sub_label_raw as varchar(512))) as rate_measurement_unit,
        trim(cast(social_norm_band_raw as varchar(255))) as social_norm_band,
        
        -- Validity Periods
        cast(effective_start_date as date) as effective_start_date,
        coalesce(cast(effective_end_date as date), '9999-12-31'::date) as effective_end_date,
        
        -- Numeric Pricing Data
        cast(value_amount_raw as numeric(12, 2)) as tariff_amount,
        lower(trim(cast(currency_raw as varchar(50)))) as currency,
        
        -- Metadata Notes
        trim(cast(value_note_raw as text)) as value_note,
        trim(cast(advance_payment_validity_raw as text)) as advance_payment_rule,
        trim(cast(table_footnote_raw as text)) as table_footnote

    from raw_source
)

select * from renamed_and_cast
where record_type = 'tariff_cell' 
  and source_lang = 'en' -- Focus layer context to uniform tracking