-- Staging capteurs : passe-plat typé depuis la source brute.
-- Les 590 colonnes sensor_XXX sont conservées telles quelles ; le nettoyage
-- numérique fin (imputation, mise à l'échelle) est délégué au pipeline ML.

select *
from {{ source('raw', 'secom_sensors') }}
