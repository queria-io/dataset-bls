-- 失業率（LNS14000000）が、失業者数 ÷ 労働力人口から計算した値と、小数 1 桁の丸めの範囲で合う
with labor as (
    select series_id, period_start, value from {{ ref('observations') }}
    where series_id in ('LNS14000000', 'LNS13000000', 'LNS11000000') and frequency = 'monthly'
)

select r.period_start, r.value, 100 * u.value / l.value as expected
from labor r
join labor u on u.series_id = 'LNS13000000' and u.period_start = r.period_start
join labor l on l.series_id = 'LNS11000000' and l.period_start = r.period_start
where r.series_id = 'LNS14000000' and abs(r.value - 100 * u.value / l.value) > 0.052
