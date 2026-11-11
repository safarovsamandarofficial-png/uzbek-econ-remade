SELECT
    pg_typeof(rate),
    COUNT(*) FILTER (WHERE rate IS NULL)
FROM raw.raw_exchange
GROUP BY pg_typeof(rate);