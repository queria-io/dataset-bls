{# 題名のない調査（州・都市圏の雇用と、求人・離職）は、分類の名前をつないで題名にする #}

with names as (
    select series_id, name, min(position) as position
    from {{ ref('stg_dimensions') }}
    group by series_id, name
),

joined as (
    select series_id, string_agg(name, ', ' order by position) as title
    from names
    group by series_id
)

select
    s.survey_code,
    s.series_id,
    coalesce(s.title, j.title) as title,
    s.is_seasonally_adjusted,
    s.base_period,
    s.begin_year,
    s.end_year,
    s.source_url
from {{ ref('stg_series') }} s
left join joined j using (series_id)
order by s.survey_code, s.series_id
