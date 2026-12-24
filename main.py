"""米国労働統計局（BLS）のデータパイプライン。

1. bls: 調査ごとの一括ファイルを取得し、形をそろえて data/ に書く
2. dbt: dbt ビルド
"""

import logging
from pathlib import Path

from dbt.cli.main import dbtRunner

from pipelines import bls

logging.basicConfig(level=logging.INFO, format="%(message)s")


def dbt_build():
    dbt = dbtRunner()
    for command in (["deps"], ["build"], ["docs", "generate"]):
        if not dbt.invoke(command).success:
            raise SystemExit(f"dbt {' '.join(command)} failed")


def fetch():
    bls.fetch_all(Path("data"))


def main():
    fetch()
    dbt_build()


if __name__ == "__main__":
    main()
