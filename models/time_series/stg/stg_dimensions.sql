{# その系列に関係のない分類は N/A と書かれているので除く #}

select
    lower(series_id[1:2]) as survey_code,
    series_id,
    dimension,
    cast(position as integer) as position,
    code,
    name
from {{ ref('raw_dimensions') }}
where name <> 'N/A'
