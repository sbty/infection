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
| [`gpu/`](gpu/) | GPU 描画のベンチマーク（公式の `ui` パッケージを使う） |
| [`kit/`](kit/README.md) | AI に書かせるための雛形と、編集のたびに検査するフック |
| [`expense/`](expense/README.md) | AI は CLI、人は画面から使う道具の見本と、操作コストの比較 |
| [`look/`](look/README.md) | 変更前後の連番画像から、変わった所だけを取り出す CLI |
| [`results/`](results/) | バージョンごとの計測結果 |
| [`wiki/`](wiki/index.md) | AI に読ませる資料。確認済みのことだけを書く |
| [`skills/blood-handson/`](skills/blood-handson/SKILL.md) | エージェント用の skill |

## 試す

Blood 0.0.26 と Python 3 が必要。ベンチマークには rustc も使う。

```sh
blood test                   # ラボを実行する
python scripts/verify.py     # コード、資料、バージョン表記をまとめて検証する
python scripts/bench.py      # 計測する（約 1 分。ほかの作業を止めて実行する）
python scripts/bench_gpu.py  # GPU を計測する（Windows のみ、約 30 秒）
```

## 新しいプロジェクトを始める

```sh
python kit/new.py ../my-tool
```

検査フック、権限を分けた構成、skill が入ったワークスペースができる。詳細は [kit/README.md](kit/README.md) にある。

## skill だけを使う

`skills/blood-handson` を、エージェントが読む skill フォルダーにコピーする。Claude Code なら次のとおり。

```sh
cp -r skills/blood-handson ~/.claude/skills/
```

公式の skill は Blood に同梱されている。この skill はそれを置き換えず、実測とつまずきの記録で補う。

## 計測結果の抜粋

比は Blood / Rust の実行時間で、1 未満なら Blood が速い。条件と注意点は [wiki/performance.md](wiki/performance.md) にある。

| 処理 | 比 |
|---|---:|
| 素数ふるい | 0.82 |
| 行列積 | 1.09 |
| 安定ソート | 4.24 |
| 不安定ソート | 0.71 |
| Collatz（直列） | 0.88 |
| Collatz（並列） | 0.78 |
| レイマーチング（直列） | 1.08 |
| レイマーチング（並列） | 1.06 |

GPU 描画（Direct3D 12、内蔵 GPU）は、三角形 1 万個の 1 フレームが約 8 ms だった。詳細は [wiki/graphics.md](wiki/graphics.md) にある。

## 画面操作と CLI 操作の比較

同じ作業を AI にさせると、画面操作の費用は CLI の 2.7 倍、ターン数は 2.4 倍だった（Haiku 5.5、自作の小さなアプリ）。
条件は [計測結果](results/0.0.26/ops.md)、作り方は [wiki/agent-cli.md](wiki/agent-cli.md) にある。

## 画面・ゲーム・映像の点検

48 コマの変更前後を AI に点検させると、全コマを見せるより、`look` で絞ってから見せるほうが正確で安かった（Haiku 5.5、自作の単純な場面）。

| 見せ方 | 見つけた不具合 | 費用（USD） |
|---|---:|---:|
| 1 コマずつ | 54/60 | 0.0196 |
| 4 コマずつの一覧 | 47/60 | 0.0076 |
| `look` で絞ってから | 59/60 | 0.0055 |

条件と、道具を直しながら 3 回測った経緯は [計測結果](results/0.0.26/look.md) にある。

## バージョンを上げる

手順は [wiki/versions.md](wiki/versions.md) にある。

## ライセンス

[MIT](LICENSE)
