{{ config(
    materialized='table'
) }}

select
    record_id,
    scraped_at,
    page_updated_date,
    utility_type,
    consumer_category,
    rate_measurement_unit,
    social_norm_band,
    effective_start_date,
    effective_end_date,
    is_currently_active,
    duration_days,
    tariff_amount,
    currency,
    source_url
from {{ ref('int_utility_tariffs_historical') }}
order by utility_type, effective_start_date desc