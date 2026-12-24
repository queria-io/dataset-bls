-- 値の系列は、系列の一覧に必ずある。時期の書き方も全部読めている
select distinct series_id from {{ ref('observations') }}
where series_id not in (select series_id from {{ ref('series') }}) or frequency is null
