"""米国労働統計局（BLS）の調査ごとの一括ファイルを取得する。

https://download.bls.gov/pub/time.series/<調査>/ に、タブ区切りのファイルがある。

- <調査>.series: 系列の一覧。分類のコードの列は調査ごとに違う
- <調査>.data.<番号>.<範囲>: 値。1 つに全部入っている調査と、範囲ごとに分かれている調査がある
- <調査>.<分類>: 分類のコードと名前

分類の列は調査ごとに違うので、series_dimensions（系列×分類）の縦長の表にそろえる。
配布元は連絡先のない取得を断り、続けざまの取得も控えるよう求めているので、1 本ずつ間を空けて取る。
"""

import logging
import re
import time
from pathlib import Path

import duckdb

from shared.fetch import fetch

logger = logging.getLogger("pipelines")

ROOT = "https://download.bls.gov/pub/time.series"
HEADERS = {
    "User-Agent": "Queria usuda.yudai@flo8s.com",
    "Accept-Encoding": "gzip",
}
INTERVAL = 0.5

# 調査のコード: (英語の名前, 値のファイルの番号)。
# 番号が None なら 0.Current（直近の系列だけの重複したファイル）以外を全部取る
SURVEYS: dict[str, tuple[str, str | None]] = {
    "cu": ("Consumer Price Index - All Urban Consumers", None),
    "cw": ("Consumer Price Index - Urban Wage Earners and Clerical Workers", None),
    "su": ("Chained CPI - All Urban Consumers", None),
    "ap": ("Consumer Price Index - Average Price Data", None),
    "wp": ("Producer Price Index - Commodity Data", None),
    "pc": ("Producer Price Index - Industry Data", None),
    "ei": ("Import/Export Price Indexes", None),
    "ce": ("Employment, Hours, and Earnings - National", r"0\."),
    "sm": ("Employment, Hours, and Earnings - State and Metro Area", r"1\.AllData"),
    "ln": ("Labor Force Statistics from the Current Population Survey", None),
    # 州ごとのファイルは、地域の種類ごとのファイルと重なる
    "la": ("Local Area Unemployment Statistics", r"([2-5]|6\d)\."),
    "jt": ("Job Openings and Labor Turnover Survey", r"1\.AllItems"),
    "ci": ("Employment Cost Index", r"1\.AllData"),
    "pr": ("Major Sector Productivity and Costs", r"1\.AllData"),
}

READ = (
    "auto_detect=false, delim='\t', header=false, skip=1, all_varchar=true, quote='', escape='',"
    " null_padding=true"
)


def get(url: str) -> bytes:
    time.sleep(INTERVAL)
    return fetch(url, headers=HEADERS, timeout=300)


def list_files(survey: str) -> list[str]:
    page = fetch(
        f"{ROOT}/{survey}/", headers={"User-Agent": HEADERS["User-Agent"]}
    ).decode()
    return re.findall(rf">({survey}\.[^<]+)</A>", page, re.IGNORECASE)


def is_data(name: str, pattern: str | None) -> bool:
    match = re.fullmatch(r"\w+\.data\.(.+)", name)
    if not match:
        return False
    if pattern is None:
        return not match[1].startswith("0.")
    return re.match(pattern, match[1]) is not None


def is_code_table(name: str) -> bool:
    return re.fullmatch(r"\w+\.(?!series$|txt$|contacts$|aspect$|period$|areamaps$|map_info$)\w+", name) is not None


def columns(path: Path) -> list[str]:
    with duckdb.connect() as con:
        line = con.execute(
            "select content from read_csv(?, columns={'content': 'VARCHAR'}, delim='\\0',"
            " header=false, quote='') limit 1",
            [str(path)],
        ).fetchone()[0]
    return [column.strip() for column in line.split("\t")]


def table(path: Path) -> str:
    """値の前後の空白を除いて読む SQL。"""
    names = columns(path)
    types = ", ".join(f"'{name}': 'VARCHAR'" for name in names)
    trimmed = ", ".join(f"nullif(trim({name}), '') as {name}" for name in names)
    return f"(select {trimmed} from read_csv('{path}', {READ}, columns={{{types}}}))"


def write_observations(con: duckdb.DuckDBPyConnection, paths: list[Path], out: Path) -> None:
    con.execute(f"""
        copy (
            select distinct
                trim(series_id) as series_id, year, period, trim(value) as value,
                nullif(trim(footnote_codes), '') as footnote_codes
            from read_csv({[str(path) for path in paths]}, {READ}, columns={{
                'series_id': 'VARCHAR', 'year': 'VARCHAR', 'period': 'VARCHAR',
                'value': 'VARCHAR', 'footnote_codes': 'VARCHAR'}})
        ) to '{out}' (compression zstd)
    """)


def write_series(con: duckdb.DuckDBPyConnection, series: Path, out: Path) -> None:
    names = columns(series)
    title = "series_title" if "series_title" in names else "null"
    # 基準の期間の列の名前は調査ごとに違う
    base = next((n for n in ("base_period", "base_date", "base_year") if n in names), "null")
    con.execute(f"""
        copy (
            select series_id, {title}::varchar as title, seasonal_code, {base}::varchar as base_period,
                begin_year, end_year
            from (select *, {'seasonal' if 'seasonal' in names else 'null'}::varchar as seasonal_code
                  from {table(series)})
        ) to '{out}'
    """)


def dimension_queries(series: Path, code_tables: list[Path]) -> list[str]:
    """系列のコードの列と、そのコードの名前の表を結ぶ SQL を、分類ごとに作る。"""
    series_columns = columns(series)
    queries = []
    for path in code_tables:
        names = columns(path)
        # 「業種と品目」のように 2 列で 1 つの名前が決まる表がある。最後の列がその表の分類
        keys = [n for n in names if n in series_columns and n.endswith("_code")]
        labels = [n for n in names if n.endswith(("_name", "_text"))]
        if not keys or path.stem.endswith("footnote"):
            continue
        join = " and ".join(f"s.{key} = c.{key}" for key in keys)
        position = series_columns.index(keys[-1])
        queries.append(f"""
            select s.series_id, '{keys[-1].removesuffix("_code")}' as dimension, {position} as position,
                s.{keys[-1]} as code, c.{labels[-1]} as name
            from {table(series)} s join {table(path)} c on {join}
        """)
    return queries


def fetch_survey(survey: str, out: Path) -> tuple[Path, list[Path]]:
    """調査 1 つのファイルを取得して値と系列を Parquet に直し、系列と分類のファイルを返す。"""
    downloads = out / "downloads" / survey
    downloads.mkdir(parents=True, exist_ok=True)
    pattern = SURVEYS[survey][1]
    names = list_files(survey)

    def save(name: str) -> Path:
        path = downloads / f"{name}.gz"
        path.write_bytes(get(f"{ROOT}/{survey}/{name}"))
        return path

    data = [save(name) for name in names if is_data(name, pattern)]
    codes = [save(name) for name in names if is_code_table(name)]
    series = save(f"{survey}.series")
    if not data:
        raise RuntimeError(f"{survey}: 値のファイルが見つからない")
    with duckdb.connect() as con:
        write_observations(con, data, out / "observations" / f"{survey}.parquet")
        write_series(con, series, out / "series" / f"{survey}.parquet")
    logger.info("%s: 値のファイル %d 個、分類 %d 個", survey, len(data), len(codes))
    return series, codes


def fetch_all(out: Path) -> None:
    for name in ("observations", "series"):
        (out / name).mkdir(parents=True, exist_ok=True)
    files = {survey: fetch_survey(survey, out) for survey in SURVEYS}
    with duckdb.connect() as con:
        dimensions = [q for series, codes in files.values() for q in dimension_queries(series, codes)]
        con.execute(f"copy ({' union all '.join(dimensions)}) to '{out}/dimensions.parquet'")
        footnotes = [
            f"select '{survey}' as survey_code, footnote_code, footnote_text from {table(path)}"
            for survey, (_, codes) in files.items()
            for path in codes
            if path.stem.endswith("footnote")
        ]
        con.execute(f"copy ({' union all '.join(footnotes)}) to '{out}/footnotes.parquet'")
        con.execute("create table surveys (survey_code varchar, title varchar)")
        con.executemany("insert into surveys values (?, ?)", [[k, v[0]] for k, v in SURVEYS.items()])
        con.execute(f"copy surveys to '{out}/surveys.parquet'")
