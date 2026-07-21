-- Staging labels : typage + dérivation de la cible binaire et de features
-- temporelles portables (compatibles Snowflake).

select
    obs_id,
    label,
    is_fail,
    cast(measured_at as timestamp) as measured_at,
    extract(hour from measured_at)      as hour_of_day,
    extract(dow from measured_at)       as day_of_week,
    cast(measured_at as date)           as measured_date
from {{ source('raw', 'secom_labels') }}
