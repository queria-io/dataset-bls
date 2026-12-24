{# 値。系列に絞り込んで読むことが多いので、その順に並べる #}

select *, 'https://data.bls.gov/timeseries/' || series_id as source_url
from {{ ref('stg_observations') }}
order by survey_code, series_id, frequency, period_start
