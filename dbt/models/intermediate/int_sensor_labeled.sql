-- Intermediate : jointure capteurs + labels sur obs_id.
-- Une ligne par observation, prête pour l'ingénierie de features aval.

with sensors as (
    select * from {{ ref('stg_secom_sensors') }}
),

labels as (
    select * from {{ ref('stg_secom_labels') }}
)

select
    labels.obs_id,
    labels.measured_at,
    labels.measured_date,
    labels.hour_of_day,
    labels.day_of_week,
    labels.label,
    labels.is_fail,
    sensors.* exclude (obs_id)
from labels
inner join sensors
    on labels.obs_id = sensors.obs_id
