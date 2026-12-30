---
blood: 0.0.26
verified: 2026-12-30
---

# 診断コードと直し方

`python scripts/refusals.py --record` が `refusals/*.txt` から生成する。手で編集しない。
各ケースの「誤」は実際に拒否され、「正」は `blood check` を通ることを確認済み。
`accepted` は、公式 skill が避けるよう書いているがコンパイラは受理する、という意味。

## `syntax_error`: `as` で型変換する

ケース: `refusals/as_cast.txt`

> Blood has no `as` cast operator; use `.to_u64()` instead

誤:

```text
pub fn f(x: u32) -> u64 { x as u64 }
```

正:

```text
pub fn f(x: u32) -> u64 { x.to_u64() }
```

## `unbound_name`: `Some(x)` を裸で書く

ケース: `refusals/bare_some.txt`

> Some（hint: `Some(x)` is `.Some(x)`）

誤:

```text
pub fn f() -> Option<u64> { Some(1) }
```

正:

```text
pub fn f() -> Option<u64> { .Some(1) }
```

## `syntax_error`: `/* */` コメントを使う

ケース: `refusals/block_comment.txt`

> Blood has no `/*` block comments; write each line as a `//` comment

誤:

```text
/* one */
pub fn f() -> u64 { 1 }
```

正:

```text
// one
pub fn f() -> u64 { 1 }
```

## `syntax_error`: `for` の見出しに末尾クロージャを裸で書く

ケース: `refusals/closure_in_header.txt`

> trailing brace closure cannot be written unparenthesized in a `for` header; write `f({ x => ... })` or `(f { x => ... })`

誤:

```text
pub fn f(xs: Vec<u64>) -> u64 {
    let n: u64 = 0
    for x in xs.map { x => x + 1 } { n += x }
    n
}
```

正:

```text
pub fn f(xs: Vec<u64>) -> u64 {
    let n: u64 = 0
    let ys = xs.map { x => x + 1 }
    for x in ys { n += x }
    n
}
```

## `unknown_field`: `len` をフィールドとして読む

ケース: `refusals/len_field.txt`

> no `len` field on this type: use one of the type's fields, or call the length method `x.len()`（hint: `len` and `is_empty` are methods: write `v.len()` (on `str`, `[T]`, `[T; N]`, `Vec<T>`, `Map<K, V>`, `Set<T>` and `std.bytes.Bytes`) and `v.is_empty()`, and use `v.cap()` only where the collection declares it）

誤:

```text
pub fn f(xs: Vec<u64>) -> u64 { xs.len }
```

正:

```text
pub fn f(xs: Vec<u64>) -> u64 { xs.len() }
```

## `old_syntax`: Rust の `let mut` を書く

ケース: `refusals/let_mut.txt`

> `let mut` was removed; write `let` instead (locals are mutable until borrowed)

誤:

```text
pub fn f() -> u64 {
    let mut n: u64 = 0
    n += 1
    n
}
```

正:

```text
pub fn f() -> u64 {
    let n: u64 = 0
    n += 1
    n
}
```

## `live_view`: ビューが生きている間に元を書き換える

ケース: `refusals/live_view.txt`

> cannot mutate or move `v` while view `first` borrows it (borrowed at expr 1) — finish using `first` first or `.clone()` it

誤:

```text
pub fn f(mut v: Vec<str>) -> u64 {
    let first = v[0]
    v.push("x")
    first.len()
}
```

正:

```text
pub fn f(mut v: Vec<str>) -> u64 {
    let first = v[0].clone()
    v.push("x")
    first.len()
}
```

## `unhandled_failure`: `fails` を宣言せずに `?` で伝播する

ケース: `refusals/missing_fails.txt`

> `std.Overflow` is not handled here — add `std.Overflow` to this function's `fails { ... }` clause (`fails { std.Overflow }` where it has none), or handle it with `try { ... } catch { std.Overflow { .. } => ... }`（hint: add `fails { std.Overflow }` to the signature to propagate this failure, or handle it here: `try { ... } catch { std.Overflow { .. } => ... }` (inside a `test "..." { ... }` block no `fails` row is needed)）

誤:

```text
pub fn f(s: str) -> u64 { std.num.parse_u64(s)? }
```

正:

```text
pub fn f(s: str) -> u64 fails { std.Malformed, std.Overflow } { std.num.parse_u64(s)? }
```

## `service_wiring`: `needs` を宣言せずに I/O を呼ぶ

ケース: `refusals/missing_needs.txt`

> this call needs `std.sys.Fs`, which the enclosing definition does not hold — write `needs { std.sys.Fs }` on it, or provide it at the root（hint: add `needs { std.sys.Fs }` after the return type (`fn f(...) -> R needs { std.sys.Fs }`), or at `main` or `test` provide a layer (`provide { MyLayer } { ... }`) or an `extern service` directly）

誤:

```text
pub fn f() -> bool fails { std.sys.IoError } { std.sys.Fs.exists("a")? }
```

正:

```text
pub fn f() -> bool needs { std.sys.Fs } fails { std.sys.IoError } { std.sys.Fs.exists("a")? }
```

## `cannot_mutate_immutable_borrow`: 読み取り借用の引数を書き換える

ケース: `refusals/mutate_borrow.txt`

> this argument is a read borrow, so it cannot be passed `mut`: declare that parameter `mut p: T` in the signature, or pass an owned `p.clone()` here

誤:

```text
pub fn f(v: Vec<u64>) { v.push(1) }
```

正:

```text
pub fn f(mut v: Vec<u64>) { v.push(1) }
```

## `syntax_error`: パス区切りに `::` を使う

ケース: `refusals/path_colons.txt`

> a path uses dots: `Vec.new`

誤:

```text
pub fn f() -> Vec<u64> { Vec::new() }
```

正:

```text
pub fn f() -> Vec<u64> { Vec.new() }
```

## `accepted`: クロージャを `|x|` で書く

ケース: `refusals/pipe_closure.txt`

誤:

```text
pub fn f(xs: Vec<u64>) -> Vec<u64> { xs.map(|x| x + 1) }
```

正:

```text
pub fn f(xs: Vec<u64>) -> Vec<u64> { xs.map { x => x + 1 } }
```

## `invalid_operator`: `+` で文字列を連結する

ケース: `refusals/str_plus.txt`

> found `str`; `str` has no `+`: interpolate, `"${a}${b}"` or `"${a}y"`, or append to an owned copy, `let s = a.clone(); s.push(b)`

誤:

```text
pub fn f(a: str, b: str) -> str { a + b }
```

正:

```text
pub fn f(a: str, b: str) -> str { "$a$b" }
```

## `untyped_literal`: 型の決まらないリテラルにメソッドを呼ぶ

ケース: `refusals/untyped_literal.txt`

> the literal has no type from its slot: annotate the binding (`let n: u64 = 0`), suffix it (`1u64`), or type the field or parameter it fills

誤:

```text
pub fn f() -> u64 { 5.black_box() }
```

正:

```text
pub fn f() -> u64 { 5u64.black_box() }
```

## `use_after_move`: move した値をもう一度使う

ケース: `refusals/use_after_move.txt`

> use of moved value `v` (moved at expr 5) — `.clone()` `v` before moving it

誤:

```text
pub fn eat(move v: Vec<u64>) -> u64 { v.len() }
pub fn f() -> u64 {
    let v: Vec<u64> = [1]
    let n = eat(move v)
    n + v.len()
}
```

正:

```text
pub fn eat(move v: Vec<u64>) -> u64 { v.len() }
pub fn f() -> u64 {
    let v: Vec<u64> = [1]
    let n = v.len()
    n + eat(move v)
}
```
