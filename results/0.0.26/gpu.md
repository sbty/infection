# GPU 計測結果: Blood 0.0.26

`python scripts/bench_gpu.py` が生成する。手で編集しない。

- date: 2026-12-30
- blood: blood 0.0.26 (#2be6ca2d, store vintage #33f2e756)
- os: Windows-11-10.0.26300-SP0
- cpu: AMD Ryzen 5 7535HS with Radeon Graphics
- adapters: AMD Radeon(TM) Graphics 31.0.12044.37003, NVIDIA GeForce RTX 4050 Laptop GPU 32.0.15.9579
- rounds: 3

1280x800 の画面外描画で、シーン構築、投入、描画完了待ち、画素の読み戻しまでを含む 1 フレームの中央値。

| 三角形 | うち構築 ms | GPU ms | WARP ms | WARP / GPU |
|---:|---:|---:|---:|---:|
| 0 | 0.01 | 0.6 | 0.7 | 1 |
| 1,000 | 0.12 | 1.2 | 21.8 | 18 |
| 10,000 | 0.99 | 8.2 | 200.6 | 25 |
| 100,000 | 9.62 | 66.6 | 省略 | - |

「省略」は、前の規模で 1 フレームが 100 ms を超えたため測っていない。
