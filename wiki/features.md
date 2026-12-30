---
blood: 0.0.26
verified: 2026-12-30
---

# 特徴とラボ

どのラボもテストつきで、`blood test labs/<file>` で単独実行できる。

| 特徴 | 確かめたこと | コード |
|---|---|---|
| 所有権 | 引数は既定で読み取り借用。変更は `mut`、消費は `move` を、宣言と呼び出しの両方に書く。ライフタイム注釈なしでビューを返せ、そのとき heap 確保は 0 回 | `labs/ownership.blood` |
| サービス | `needs { std.sys.Fs }` と書いた関数は、テストで `std.sys.MemFs` に差し替えられる | `labs/services.blood` |
| 型つきの失敗 | `fails { E }` で宣言し、`catch` で別の型に変換し、`try f()` で `Result` にする | `labs/services.blood` |
| プロパティテスト | `(seed: u64, mut t: std.Tape)` を取るテストは入力を生成する。失敗すると入力を縮小し、再現用トークンを出す | `labs/properties.blood` |
| 構造化並行 | `race` は最初の結果を返す。`Tasks.Deterministic` では仮想時間で動く。`par_map` は入力順を保つ | `labs/concurrency.blood` |
| コード生成 | `@derive(std.Json)` でエンコードとデコードができる | `labs/derive_json.blood` |
| budget | `@budget(max_heap_allocs: 0)` で「確保しない」ことをテストにできる | `labs/budget.blood` |
| capability | `package.blood` に `caps: []` と書くと、`main` が `std.sys.Host` を提供した時点で `service_wiring` で拒否される | （手動確認） |

## 縮小の実例

公式 README の誤った `page_count`（切り捨て除算）を実行すると、次のようになった。

```text
fail cases=1 seed=0: assertion_failed: 525 < 535
shrink: 14/192 probes
reduced: bt1_6_p.fits_0_1
rerun: blood test --replay bt1_6_p.fits_0_1 --engine vm
```

入力 535 が 1 まで縮んだ。
失敗を直すときは、`rerun:` の行をそのまま実行して再現する。

## まだ試していないもの

`verify` によるモデル検査、WebAssembly、FFI、`ui` のウィンドウと操作、Linux と macOS での動作。
