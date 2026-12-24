{# 時期の書き方は M01〜M12（月）、Q01〜Q04（四半期）、S01・S02（半期）。
   M13・Q05・S03・A01 は年の値で、同じ年の値が 2 つの書き方で入っている系列があるので重複を除く #}

with periods as (
    select
        lower(series_id[1:2]) as survey_code,
        series_id,
        case
            when period in ('M13', 'Q05', 'S03', 'A01') then 'annual'
            when period[1] = 'M' then 'monthly'
            when period[1] = 'Q' then 'quarterly'
            when period[1] = 'S' then 'semiannual'
        end as frequency,
        cast(year as integer) as year,
        cast(period[2:] as integer) as number,
        try_cast(value as double) as value,
        footnote_codes
    from {{ ref('raw_observations') }}
)

select distinct
    survey_code,
    series_id,
    frequency,
    make_date(
        year,
        case frequency
            when 'monthly' then number
            when 'quarterly' then number * 3 - 2
            when 'semiannual' then number * 6 - 5
            else 1
        end,
        1
    ) as period_start,
    value,
    footnote_codes
from periods
