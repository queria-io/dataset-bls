-- 1 行が 1 系列の 1 時期
select series_id, frequency, period_start, count(*) as n
from {{ ref('observations') }}
group by all
having count(*) > 1
