select survey_code, title, 'https://download.bls.gov/pub/time.series/' || survey_code || '/' as source_url
from {{ ref('raw_surveys') }}
