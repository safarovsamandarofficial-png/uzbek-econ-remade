{{ config(
    materialized='ephemeral'
) }}

with staging as (
    select * from {{ ref('stg_utility_tariffs') }}
),

enriched as (
    select
        *,
        -- Mark whether this rate is currently operational or legacy historic
        case 
            when current_date >= effective_start_date and current_date <= effective_end_date then true
            else false
        end as is_currently_active,

        -- Calculate tracking historical span length in days
        case 
            when effective_end_date = '9999-12-31'::date then null
            else (effective_end_date - effective_start_date)
        end as duration_days

    from staging
)

select * from enriched