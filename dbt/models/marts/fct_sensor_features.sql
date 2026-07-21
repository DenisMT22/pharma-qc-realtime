-- Mart analytique : table de features consommée par l'entraînement et le
-- scoring. Matérialisée en table pour des lectures rapides et reproductibles.

select *
from {{ ref('int_sensor_labeled') }}
