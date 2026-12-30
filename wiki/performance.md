---
blood: 0.0.26
verified: 2026-12-30
---

# 性能

数値の正本は [results/0.0.26/bench.md](../results/0.0.26/bench.md)。
コードは `bench/main.blood` と、同じ処理を書いた `bench/rival.rs`。

## 条件

- Rust 側も `overflow-checks=yes` と `x86-64-v3` でビルドし、Blood の既定に合わせた。
- 5 ラウンドを交互に実行し、チェックサムが一致したときだけ記録する。
- ノート PC 1 台、Windows での結果である。Blood の Windows 対応は実験的で、Linux では変わりうる。
- 短い処理は実行ごとに 1〜2 割ほど動く。`sieve` の比は、計測を繰り返すと 0.8〜1.1 の間で動いた。この程度の差は、差がないものとして読む。

## 読み取れること

- 配列走査、行列積、レイマーチング（`sieve`、`matmul`、`raymarch`）は Rust とほぼ同じ速さだった。
- `v.sort()` は `v.sort_unstable()` の約 9 倍、Rust の安定ソートの約 4 倍の時間がかかった。`u64` のように等しい要素を区別できない型では `sort_unstable()` を使う。
- `map_1m` は Blood が速いが、条件は対等ではない。`std.Map` のハッシュはシードなしの高速なもので、Rust の既定は HashDoS 対策つきの SipHash である。信頼できない入力には `std.SecureMap` を使う。
- `text_1m` も API が違う。Blood は `Bytes.push_u64`、Rust は汎用の `writeln!` を使っている。言語の速度差ではなく、標準 API を素直に書いたときの差と読む。
- `par_map_dynamic` は 12 スレッドの環境で、直列の約 7.5 倍の速さになった。
- 描画については [graphics.md](graphics.md) にまとめた。

## 開発ループ

- 変更なしの `blood check` は 0.2 秒弱、関数を 1 つ足した直後は約 1 秒だった。
- 変更なしの `blood test` は約 1.5 秒かかった。テスト 11 件のうち、結果を再利用したのは 5 件だけである。
- 再利用されたのは純粋なテストだった。`MemFs`、`Tasks` を `provide` するテストと、`std.perf.heap_allocs()` を読むテストは毎回実行された。

計算を純粋な関数に切り出し、サービスを使うテストと分けておくと、再実行が減る。
編集中は `blood test labs/budget.blood` のように対象を絞る。
