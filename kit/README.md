# AI コーディング用の開発キット

Blood 0.0.26 のプロジェクトを、AI エージェントに書かせる前提で作る雛形。

```sh
python kit/new.py ../my-tool
cd ../my-tool
blood test
blood run app.main -- AGENTS.md
```

| 仕組み | 場所 | 働き |
|---|---|---|
| 即時の検査 | `.claude/hooks/blood_check.py` | Claude Code が `.blood` を編集するたびに `blood check` を走らせ、拒否されたら診断を返す |
| 権限の分離 | `core/` と `app/` | `core` は `caps: []` の純粋な計算、`app` は I/O だけの外側。`core` で出力などを提供するとコンパイルで拒否される |
| 失敗の再現 | `AGENTS.md` | テスト失敗時の `rerun:` の行で、縮小済みの入力を再現してから直す |
| Blood の知識 | `.claude/skills/blood-handson` | このリポジトリの skill を生成時にコピーする |

## 前提と制約

- Blood 0.0.26 と Python 3 が必要。フックは `python` を呼ぶので、`python3` しかない環境では `.claude/settings.json` を書き換える。
- フックは Claude Code 用である。ほかのエージェントでは `AGENTS.md` の指示だけが効く。
- フックが見るのは Edit と Write による編集だけで、シェル経由の書き換えは検査しない。
- `caps` はサンドボックスではない。呼び出し側が渡したサービスは制限できず、AI が `package.blood` を書き換えることもできる。`caps` の差分は人間が確認する。

## 確認の範囲

`python scripts/verify.py` は、生成したプロジェクトの検査とテスト、およびフックの応答 4 種類を確かめる。
Claude Code 2.1.296 のセッション内でフックが発火し、診断が AI に届くことも確かめた（2026-12-30、Windows 11）。

キットで正答率が上がることは示せていない。
小さな課題 4 種では、キットの有無にかかわらず全問正解だった。詳細は [計測結果](../results/0.0.26/kit_eval.md) にある。
