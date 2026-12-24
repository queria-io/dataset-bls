select d.survey_code, d.series_id, d.dimension, d.position, d.code, d.name
from {{ ref('stg_dimensions') }} d
join {{ ref('series') }} using (series_id)
order by d.survey_code, d.series_id, d.position
