---
name: blood-handson
description: Blood 言語（.blood ファイル、package.blood）のコードを書く、直す、テストする、速くするときに使う。Rust の癖による誤りの直し方、エラーコード別の対処、実測に基づく API の選び方を示す。
metadata:
  blood: 0.0.26
  verified: 2026-12-30
---

# Blood ハンズオン skill

対象は Blood 0.0.26。1.0 までは後方互換がないので、学習済みの知識より手元のコンパイラを信じる。

## 始める前に

1. `blood --version` を実行する。0.0.26 以外なら、この skill の構文と数値は未確認として扱う。
2. `blood guide` を読む。標準ライブラリは `blood guide std`、個別のシグネチャは `blood show --sig std.Vec.sort` で調べる。
3. API 名を推測で書かない。似た名前は `blood map --sig 'std.Vec.*'` で探す。

## 進め方

1. 小さく書いて `blood test <file>` を回す。全体の `blood test` は区切りで使う。
2. 拒否されたら、最初の 1 件だけを直して再実行する。診断文の多くは、書くべき構文まで示す。
3. テストが失敗したら、出力の `rerun:` の行で再現してから直す。引き継ぐときもその行を渡す。
4. 計算は純粋な関数に、I/O は `needs` を持つ薄い外側に分ける。純粋なテストは結果が再利用される。
5. `caps`、`needs`、`fails` を、拒否を消すためだけに広げない。
6. 最後に `blood check`、`blood lint`、`blood test` を通す。実行ファイルがあるなら `blood build` も通す。

`blood lint` は警告だけでも終了コード 1 を返す。
テストからしか呼ばれない `pub fn` は `unwired_export` の警告になるので、公開しない関数は `priv fn` にする。

## 雛形

```blood
namespace app

@derive(Copy, Eq, Show)
pub enum LoadError { Missing, Invalid }

pub fn sum(items: [u64]) -> u64 {
    let total: u64 = 0
    for x in items { total += x }
    total
}

pub fn load(path: str) -> Vec<u64> needs { std.sys.Fs } fails { LoadError } {
    let text = std.sys.Fs.read_text(path) catch {
        std.sys.IoError { .. } => fail LoadError.Missing,
        std.Malformed { .. } => fail LoadError.Invalid,
    }
    let out: Vec<u64> = []
    for line in text.lines() {
        let n = std.num.parse_u64(line) catch {
            std.Malformed { .. } => fail LoadError.Invalid,
            std.Overflow { .. } => fail LoadError.Invalid,
        }
        out.push(n)
    }
    out
}

test "sum is pure, so its result is cached" {
    assert sum([1, 2, 3]) == 6
}

test "load runs on an in-memory file system" {
    provide { std.sys.MemFs } {
        std.sys.write_text("n.txt", "4\n5\n")?
        assert sum(load("n.txt")?) == 9
        assert (try load("none.txt")) is .Err(.Missing)
    }
}
```

## Rust の癖を直す

| 書きがち | Blood | 出るコード |
|---|---|---|
| `let mut n = 0` | `let n: u64 = 0` | `old_syntax` |
| `Vec::new()` | `Vec.new()` か `[]` | `syntax_error` |
| `x as u64` | `x.to_u64()` | `syntax_error` |
| `/* */` | `//` | `syntax_error` |
| `for x in xs.map { .. } { .. }` | 先に `let ys = xs.map { .. }` | `syntax_error` |
| `Some(1)` | `.Some(1)` | `unbound_name` |
| `xs.len` | `xs.len()` | `unknown_field` |
| `a + b`（文字列） | `"$a$b"` か `s.push(b)` | `invalid_operator` |
| `5.black_box()` | `5u64.black_box()` | `untyped_literal` |
| I/O を無宣言で呼ぶ | `needs { std.sys.Fs }` を足す | `service_wiring` |
| `?` だけで伝播する | `fails { E }` を足す | `unhandled_failure` |
| 借用引数を変更する | 宣言を `mut v: T`、呼び出しを `f(mut v)` にする | `cannot_mutate_immutable_borrow` |
| move 後に使う | 使い終えてから `move` する | `use_after_move` |
| `[x; n]`（`n` が変数） | `Vec.filled(n, x)` | `syntax_error` |
| `region` という名前 | 予約語なので別の名前にする | `syntax_error` |
| 値を捕まえるクロージャを `let` に入れる | 関数にする | `closure` |
| `let a = v[0]` のまま `v` を変更する | `v[0].clone()` にするか、先に使い終える | `live_view` |

クロージャは `{ x => .. }` と書く。`|x| ..` も 0.0.26 では通るが、公式 skill は避けるよう案内している。

## 性能

- 等しい要素の順序が不要なら `sort_unstable()` を使う。`u64` 100 万件で `sort()` の約 9 倍速かった。
- 数値を大量に文字列化するときは `std.bytes.Bytes` の `push_u64` を使う。
- CPU 処理の並列化は `std.tasks.par_map_dynamic(items, chunk) { x => .. }` を使い、`main` で `std.tasks.PoolTasks` を提供する。
- 信頼できない入力のキーには `Map` ではなく `std.SecureMap` を使う。
- 確保しないことを保証したい処理は、非公開の包みに `@budget(max_heap_allocs: 0)` をつけてテストする。
- 速さを主張する前に測る。リリースビルドで、結果の一致を確認したうえで比べる。

## AI が操作する CLI

- 1 行 1 件の JSON で出力し、絞り込み、`--dry-run`、「全部かゼロか」の一括処理を用意する。
- `cli.Command` の `Option<bool>` は値を取らないフラグになる。「なし」も指定させるなら `@derive(cli.Value)` の `enum` を使う。

## 描画

- ウィンドウや 2D 図形は `ui` を使う。追加は `blood pkg add ui --allow-ffi --allow-callback blood_ui_live_relayout_cb`。
- 1 つの canvas の三角形は 128 個まで。超えた分は黙って捨てられるので、多いときは `View.tris` を使う。
- 変更前後の見た目は、連番 PNG を `look BEFORE AFTER` で比べ、出てきた画像だけを見る。
- 確認は `--headless-render out.png` をつけて実行し、保存された画像を見る。GPU がなければ `BLOOD_UI_FORCE_WARP=1` をつける（Windows）。

## 気をつけること

- 整数の加算はあふれるとトラップするが、`to_u8()` などの変換は黙って折り返す。
- 暗号と TLS は未監査で、公式が本番利用を禁じている。
- 所有権検査には既知の抜けがある。`blood check` が通っても、メモリ安全の証明にはならない。

詳しい根拠: <https://github.com/sbty/infection/tree/main/wiki>
