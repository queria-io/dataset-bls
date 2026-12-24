select survey_code, footnote_code, footnote_text as description from {{ ref('raw_footnotes') }}
