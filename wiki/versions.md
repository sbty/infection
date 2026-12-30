---
blood: 0.0.26
verified: 2026-12-30
---

# バージョン

Blood は early pre-alpha で、1.0 までは後方互換がない。
2026-12-22 から 12-28 までの 1 週間で、v0.0.19 から v0.0.26 まで進んだ。
そのため、このリポジトリはすべての記述を 1 つのバージョンに結びつける。

| 場所 | 役割 |
|---|---|
| `package.blood` の `toolchain`（`gpu/` も同じ値） | 対象バージョンの正本 |
| wiki と skill の frontmatter `blood` | 内容を確認したバージョン |
| `results/<version>/` | そのバージョンでの計測結果。古いものも残す |

`python scripts/verify.py` は、三つの不一致を失敗にする。

## 確認した環境

| Blood | 確認日 | 環境 | 結果 |
|---|---|---|---|
| 0.0.26（`#2be6ca2d`） | 2026-12-30 | Windows 11 x86-64、rustc 1.94.1 | verify がすべて成功 |

## 更新手順

1. Windows は公式の `install.ps1` を再実行する。Linux と macOS は `blood update` を使う。
2. 同梱の `UPGRADE.md` と `api-diff.txt` を読む。置き場所は `blood guide upgrading` に書いてある。
3. ルートと `gpu/` の両方で `blood toolchain use X.Y.Z` を実行し、`gpu/` では `blood pkg update` も実行する。
4. `kit/template/` の `workspace.blood` と `AGENTS.md`、`kit/README.md` のバージョンを書き換える。
5. `python scripts/verify.py` を実行し、壊れた箇所を直す。
6. `python scripts/refusals.py --record` で診断ページを作り直し、差分を読む。
7. ほかの作業を止めて `python scripts/bench.py` と `python scripts/bench_gpu.py` を順に実行する。
8. 各ページを読み直してから、frontmatter の `blood` と `verified` を更新し、上の表に 1 行足す。
