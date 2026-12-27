# 米国労働統計局（BLS）の物価・雇用統計

米国労働省の労働統計局（BLS）が公表する物価・雇用・賃金の時系列統計です。14 調査の約 18 万系列を、年・半期・四半期・月の値で持ちます。州・都市圏・郡・市ごとの値も入っています。

| テーブル | 内容 |
| --- | --- |
| `time_series.observations` | 系列×時期の値 |
| `time_series.series` | 系列の一覧（題名、季節調整の有無、指数の基準） |
| `time_series.series_dimensions` | 系列ごとの分類（地域、品目、業種、性別など） |
| `time_series.surveys` | 調査の一覧 |
| `time_series.footnotes` | 値に付く注記の意味 |

収録している調査:

| コード | 内容 |
| --- | --- |
| `cu`・`cw`・`su` | 消費者物価指数（全都市消費者、都市の賃金労働者、連鎖指数） |
| `ap` | 食品・燃料などの平均価格 |
| `wp`・`pc` | 生産者物価指数（品目別、業種別） |
| `ei` | 輸出入物価指数 |
| `ce`・`sm` | 雇用者数・労働時間・賃金（全国、州と都市圏） |
| `ln` | 失業率・労働力人口（性別・年齢・人種・職業など） |
| `la` | 州・都市圏・郡・市の失業率 |
| `jt` | 求人・採用・離職 |
| `ci` | 雇用コスト指数 |
| `pr` | 労働生産性 |

## 出典と利用条件

- 出典: U.S. Bureau of Labor Statistics（https://www.bls.gov/）
- BLS の統計は[パブリックドメイン](https://www.bls.gov/opub/copyright-information.htm)で、許可なく使えます。BLS は出典として書くことを求めています
- 調査ごとに違うファイルの形を 1 つにそろえています。値は変えていません
- BLS.gov cannot vouch for the data or analyses derived from these data after the data have been retrieved from BLS.gov.

## 使い方

消費者物価指数（総合）の前年同月比（%）:

```sql
SELECT a.period_start, round(100 * (a.value / b.value - 1), 1) AS change
FROM bls.time_series.observations a
JOIN bls.time_series.observations b
  ON b.series_id = a.series_id AND b.frequency = a.frequency
  AND b.period_start = a.period_start - INTERVAL 1 YEAR
WHERE a.series_id = 'CUUR0000SA0' AND a.frequency = 'monthly'
ORDER BY a.period_start;
```

州ごとの最新の失業率（季節調整済み）:

```sql
SELECT area.name, o.period_start, o.value
FROM bls.time_series.observations o
JOIN bls.time_series.series s USING (series_id)
JOIN bls.time_series.series_dimensions type
  ON type.series_id = o.series_id AND type.dimension = 'area_type' AND type.name = 'Statewide'
JOIN bls.time_series.series_dimensions measure
  ON measure.series_id = o.series_id AND measure.dimension = 'measure' AND measure.name = 'unemployment rate'
JOIN bls.time_series.series_dimensions area
  ON area.series_id = o.series_id AND area.dimension = 'area'
WHERE o.survey_code = 'la' AND o.frequency = 'monthly' AND s.is_seasonally_adjusted
QUALIFY o.period_start = max(o.period_start) OVER ()
ORDER BY o.value DESC;
```

題名から系列を探す:

```sql
SELECT survey_code, series_id, title
FROM bls.time_series.series
WHERE survey_code = 'ce' AND title ILIKE '%average hourly earnings%total private%';
```

よく使う系列:

| 系列 | 内容 |
| --- | --- |
| `CUUR0000SA0` | 消費者物価指数の総合（季節調整なし） |
| `CUSR0000SA0L1E` | 食品とエネルギーを除く消費者物価指数（季節調整済み） |
| `LNS14000000` | 失業率（季節調整済み） |
| `CES0000000001` | 非農業部門の雇用者数（千人、季節調整済み） |
| `CES0500000003` | 民間部門の平均時給（ドル、季節調整済み） |
| `JTS000000000000000JOL` | 求人数（千件、季節調整済み） |

## ライセンス

このリポジトリのコードのライセンスは [MIT](LICENSE.md) です。データには適用されません。データの利用条件は、出典の説明を確認してください。
