---
blood: 0.0.26
verified: 2026-12-30
---

# Blood wiki（AI 向け）

このリポジトリで実際に動かして確かめたことだけを書く。
言語仕様の全体は、コンパイラに同梱の `blood guide` を正とする。
両者が食い違うときは、手元の `blood check` の結果を信じる。

| 知りたいこと | ページ |
|---|---|
| 言語の特徴と、それを試すコード | [features.md](features.md) |
| エラーコードの意味と直し方 | [diagnostics.md](diagnostics.md) |
| 実行時に落ちる条件と終了コード | [runtime.md](runtime.md) |
| 速い書き方、遅い書き方、開発ループの速さ | [performance.md](performance.md) |
| CPU と GPU での描画、`ui` の使いどころ | [graphics.md](graphics.md) |
| AI に書かせるプロジェクトの作り方 | [kit/README.md](../kit/README.md) |
| AI が操作する CLI の作り方 | [agent-cli.md](agent-cli.md) |
| 対象バージョンと更新手順 | [versions.md](versions.md) |

各ページの frontmatter の `blood` は、内容を確認したコンパイラのバージョンを表す。
手元の `blood --version` と違うときは、そのページを未確認として扱う。
