{# 値を取っていない系列（郡をまたぐ市の一部など、細かい地域の失業率）は除く。
   季節調整の列がない調査は、系列 ID の 3 文字目（S か U）で決まる #}

select
    lower(series_id[1:2]) as survey_code,
    series_id,
    title,
    coalesce(seasonal_code, series_id[3]) = 'S' as is_seasonally_adjusted,
    nullif(base_period, '-') as base_period,
    cast(begin_year as integer) as begin_year,
    cast(end_year as integer) as end_year,
    'https://data.bls.gov/timeseries/' || series_id as source_url
from {{ ref('raw_series') }}
where series_id in (select series_id from {{ ref('raw_observations') }})
