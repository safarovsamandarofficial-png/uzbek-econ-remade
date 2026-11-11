
SELECT
    ccy,
    validated_date,
    COUNT(*) AS row_count
FROM {{ ref('stg_exchange_rates') }}
GROUP BY ccy, validated_date
HAVING COUNT(*) > 1
