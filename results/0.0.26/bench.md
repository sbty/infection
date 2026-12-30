# 計測結果: Blood 0.0.26

`python scripts/bench.py` が生成する。手で編集しない。

- date: 2026-12-30
- blood: blood 0.0.26 (#2be6ca2d, store vintage #33f2e756)
- rustc: rustc 1.94.1 (e408947bf 2026-03-25)
- rust_flags: -O -C overflow-checks=yes -C target-cpu=x86-64-v3
- os: Windows-11-10.0.26300-SP0
- cpu: AMD Ryzen 5 7535HS with Radeon Graphics
- threads: 12
- rounds: 5

## 実行時間

中央値（括弧内は各ラウンドの中央値の最小〜最大）。比は Blood / Rust で、1 未満なら Blood が速い。

| 処理 | Blood ms | Rust ms | 比 |
|---|---:|---:|---:|
| sieve_5m | 8.5 (8.3〜9.2) | 10.4 (9.6〜11.8) | 0.82 |
| matmul_300 | 3.4 (3.4〜3.8) | 3.1 (3.0〜4.2) | 1.09 |
| sort_stable_1m | 100.5 (83.4〜126.9) | 23.7 (23.2〜25.2) | 4.24 |
| sort_unstable_1m | 11.6 (10.6〜13.3) | 16.4 (15.3〜17.1) | 0.71 |
| map_1m | 22.5 (22.1〜29.4) | 32.7 (29.8〜35.9) | 0.69 |
| text_1m | 9.6 (9.2〜9.9) | 27.9 (25.6〜30.5) | 0.34 |
| collatz_serial | 156.0 (155.3〜159.9) | 176.6 (173.6〜184.1) | 0.88 |
| raymarch_serial | 67.3 (66.9〜68.7) | 62.5 (62.1〜62.9) | 1.08 |
| collatz_parallel | 20.8 (19.8〜22.2) | 26.8 (25.7〜27.7) | 0.78 |
| raymarch_parallel | 9.1 (9.0〜9.4) | 8.6 (7.7〜9.4) | 1.06 |

## 開発ループ

`labs/` だけのパッケージで測った、プロセス起動込みの中央値。

| 操作 | ms |
|---|---:|
| check: empty store | 836 |
| test: first run | 3068 |
| check: after adding one function | 1017 |
| test: after adding one function | 1587 |
| check: nothing changed | 144 |
| test: nothing changed | 1484 |

実行ファイルのサイズ: Blood 440,320 B、Rust 217,600 B
