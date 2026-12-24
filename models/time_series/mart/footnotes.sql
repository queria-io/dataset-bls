select * from {{ ref('stg_footnotes') }} order by survey_code, footnote_code
