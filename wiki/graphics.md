---
blood: 0.0.26
verified: 2026-12-30
---

# グラフィックス

数値の正本は [bench.md](../results/0.0.26/bench.md)（CPU）と [gpu.md](../results/0.0.26/gpu.md)（GPU）。

## 手段の選び方

| 手段 | 向くもの | 確かめたこと |
|---|---|---|
| 自前の CPU 描画 | 画像生成、GPU のない環境 | 640x360 のレイマーチングが 12 スレッドで約 9 ms。Rust とほぼ同じ速さで、画素の合計値も一致した |
| `ui` パッケージ | ウィンドウ、2D の UI と図形 | Windows では Direct3D 12 で描画する。画面外描画と画素の読み戻しができる |

`gpu` パッケージはリソース管理の部品とシミュレーターで、単体では GPU に描画しない。
自前のシェーダーや 3D のパイプラインを GPU で動かす方法は、まだ試していない。

## GPU の計測

`gpu/main.blood` は、一辺 20 pt の直角三角形を 1280x800 の画面外ターゲットに描く。
`read_pixels` が GPU の完了を待つので、時間には描き終わるまでと読み戻しが含まれる。

- 1 万個で約 8 ms、10 万個で約 67 ms だった。60 fps の枠（16.7 ms）に収まるのは、この条件では 1 万個台までである。
- 同じコードを Windows のソフトウェア描画（WARP）で動かすと、1 万個で約 25 倍の時間がかかった。点灯した画素数は GPU と一致した。
- 10 万個のときの CPU 側のシーン構築は約 10 ms で、残りが投入、描画、読み戻しである。
- 三角形は大きく重なり合う。頂点処理の限界ではなく、塗りつぶしの重い場面の数値として読む。

## 知っておくこと

- `ui` は省電力側の GPU を選ぶ。内蔵 GPU と外付け GPU がある PC では内蔵側になる。公式ソースの `pkg/ui/win/d3d12_win.c` がそう実装しており、`ui` の設定で外付けに切り替える方法は見つけていない。
- `BLOOD_UI_FORCE_WARP=1` でソフトウェア描画に切り替わる。GPU のない CI で使える。
- 実行時に `--headless-render out.png` を渡すと、ウィンドウを出さずに描いて PNG を保存する。
- `ui.canvas` の 1 つの canvas に描ける三角形は 128 個までで、超えた分は黙って捨てられる。数は `Ctx.dropped()` でわかる。多いときは `View.tris` に `[ui.engine.TriInst]` を渡す。
- `ui` を足すときは `blood pkg add ui --allow-ffi --allow-callback blood_ui_live_relayout_cb` を使う。初回は取得に 1 分ほどかかった。
- `ui.tokens.Theme.Dark` と書くと `undeclared_dep` で拒否される。`ui.tokens` を依存に足すか、`.Dark` と書く。

## 測っていないもの

実際のウィンドウでの fps と遅延、外付け GPU、テキスト描画、Linux と macOS。
