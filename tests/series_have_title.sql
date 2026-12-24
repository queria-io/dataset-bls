-- どの系列にも題名と分類がある
select series_id from {{ ref('series') }}
where title is null or series_id not in (select series_id from {{ ref('series_dimensions') }})
