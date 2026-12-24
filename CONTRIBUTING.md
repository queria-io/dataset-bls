# ビルドと更新

データセットの概要は [README.md](README.md) にあります。ここにはこのリポジトリでデータセットをビルド・更新する手順を書きます。

```bash
git clone https://github.com/queria-io/dataset-shared.git shared  # 更新は git -C shared pull
uv sync
scripts/build.sh   # fdl checkout → python main.py → fdl commit
```

https://download.bls.gov/pub/time.series/ から、調査ごとの一括ファイルを取得します（4 分ほど、圧縮して約 270MB）。毎週月曜に取り直します。

BLS は、連絡先のない取得を断り、1 秒に何度も取得しないよう求めています。`pipelines/bls.py` は User-Agent に連絡先を入れ、1 本ずつ間を空けて取ります。並列にしないでください。

## 調査を足す

`pipelines/bls.py` の `SURVEYS` に、調査のコードと英語の名前を足します。値のファイルが 1 つにまとまっている調査は、その番号を書きます。分類の列は自動で `series_dimensions` に入ります。

## 入れていないもの

- `la` のうち、郡をまたぐ市の一部など 4 種類の細かい地域。州ごとのファイルにしかなく、ほかの値と重なるため
- 職業別の雇用と賃金（`oe`）、消費支出（`cx`）、業種別の生産性（`ip`）など、上にない調査
