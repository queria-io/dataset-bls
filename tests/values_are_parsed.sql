-- 値がない行は、配布元が - と書いた行だけで、ほかの書き方の値を読み落としていない
select distinct value from {{ ref('raw_observations') }}
where try_cast(value as double) is null and value is distinct from '-'
