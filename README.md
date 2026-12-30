# infection

プログラミング言語 [Blood](https://github.com/anomalyco/blood) を、AI コーディングエージェントと一緒に効率よく書くためのハンズオン。
特徴を小さなコードで試し、性能を測り、わかったことを skill と wiki にまとめる。

> **対象バージョン: Blood 0.0.26**（2026-12-30 に Windows 11 x86-64 で確認）
>
> Blood は early pre-alpha で、1.0 までは後方互換がない。ほかのバージョンでは動かないことがある。
> 非公式のプロジェクトで、Blood の開発元とは関係がない。

## 中身

| 場所 | 内容 |
|---|---|
| [`labs/`](labs/) | 特徴ごとの短いコードとテスト |
| [`refusals/`](refusals/) | AI が書きがちな誤りと正しい書き方の組 |
| [`bench/`](bench/) | 同じ処理を Blood と Rust で書いたベンチマーク |
| [`results/`](results/) | バージョンごとの計測結果 |
| [`wiki/`](wiki/index.md) | AI に読ませる資料。確認済みのことだけを書く |
| [`skills/blood-handson/`](skills/blood-handson/SKILL.md) | エージェント用の skill |

## 試す

Blood 0.0.26 と Python 3 が必要。ベンチマークには rustc も使う。

```sh
blood test                   # ラボを実行する
python scripts/verify.py     # コード、資料、バージョン表記をまとめて検証する
python scripts/bench.py      # 計測する（約 1 分。ほかの作業を止めて実行する）
```

## skill を使う

`skills/blood-handson` を、エージェントが読む skill フォルダーにコピーする。Claude Code なら次のとおり。

```sh
cp -r skills/blood-handson ~/.claude/skills/
```

公式の skill は Blood に同梱されている。この skill はそれを置き換えず、実測とつまずきの記録で補う。

## 計測結果の抜粋

比は Blood / Rust の実行時間で、1 未満なら Blood が速い。条件と注意点は [wiki/performance.md](wiki/performance.md) にある。

| 処理 | 比 |
|---|---:|
| 素数ふるい | 1.02 |
| 行列積 | 1.08 |
| 安定ソート | 4.50 |
| 不安定ソート | 0.69 |
| Collatz（直列） | 0.87 |
| Collatz（並列） | 0.79 |

## バージョンを上げる

手順は [wiki/versions.md](wiki/versions.md) にある。

## ライセンス

[MIT](LICENSE)
