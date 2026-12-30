# 計測結果: Blood 0.0.26

`python scripts/bench.py` が生成する。手で編集しない。

- date: 2026-12-30
- blood: blood 0.0.26 (#2be6ca2d, store vintage #33f2e756)
- rustc: rustc 1.94.1 (e408947bf 2026-03-25)
- rust_flags: -O -C overflow-checks=yes -C target-cpu=x86-64-v3
- os: Windows-11-10.0.26300-SP0
- cpu: AMD Ryzen 5 7535HS with Radeon Graphics
- threads: 12
- rounds: 7

## 実行時間

中央値（括弧内は各ラウンドの中央値の最小〜最大）。比は Blood / Rust で、1 未満なら Blood が速い。

| 処理 | Blood ms | Rust ms | 比 |
|---|---:|---:|---:|
| sieve_5m | 11.4 (9.3〜12.3) | 11.2 (9.8〜14.1) | 1.02 |
| matmul_300 | 3.7 (3.4〜4.0) | 3.4 (3.1〜4.2) | 1.08 |
| sort_stable_1m | 115.9 (79.3〜135.1) | 25.7 (23.5〜29.1) | 4.50 |
| sort_unstable_1m | 11.8 (10.9〜13.9) | 17.0 (16.2〜20.4) | 0.69 |
| map_1m | 27.4 (23.8〜34.0) | 38.8 (33.9〜54.3) | 0.71 |
| text_1m | 10.6 (9.5〜12.8) | 31.2 (30.1〜39.9) | 0.34 |
| collatz_serial | 168.4 (162.3〜180.4) | 192.9 (186.0〜211.7) | 0.87 |
| collatz_parallel | 22.3 (19.3〜23.1) | 28.1 (24.4〜29.8) | 0.79 |

## 開発ループ

`labs/` だけのパッケージで測った、プロセス起動込みの中央値。

| 操作 | ms |
|---|---:|
| check: empty store | 1112 |
| test: first run | 3279 |
| check: after adding one function | 1240 |
| test: after adding one function | 1832 |
| check: nothing changed | 173 |
| test: nothing changed | 1738 |

実行ファイルのサイズ: Blood 442,880 B、Rust 205,312 B
