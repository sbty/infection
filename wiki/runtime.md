---
blood: 0.0.26
verified: 2026-12-30
---

# 実行時の挙動

| 状況 | 結果 |
|---|---|
| 整数の `+` があふれる | `blood trap: integer_overflow` で停止し、終了コードは 101。`blood run` と `blood run --release` の両方で同じ |
| `@overflow(wrap)` をつけた関数であふれる | 折り返す。`u8` の 250 + 10 は 4 |
| 大きい整数を小さい型に変換する | トラップせずに折り返す。`300u64.to_u8()` は 44 |
| `@budget(max_heap_allocs: 0)` の関数が確保する | `blood trap: heap_budget_exceeded`。テストは失敗になる |
| `entry` のないパッケージで `blood run` | 終了コード 2。`package.blood` に `entry: "pkg.main"` を足す |

加算はトラップするのに変換は黙って折り返す。
この非対称は見落としやすいので、変換の前に `std.num.clamp` で範囲を絞る。
