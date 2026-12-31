# expense

経費申請を承認、却下する小さな道具。**Blood 0.0.26** 用。
AI は CLI から、人は画面から、同じ規則で操作する。計測用の見本で、ログインや操作の記録はない。

| ファイル | 内容 |
|---|---|
| `core.blood` | 規則。入出力を持たない |
| `main.blood` | CLI。カレントディレクトリーの `expenses.json` を読み書きする |
| `gui.py`、`gui.html` | CLI を呼ぶだけの画面。このパソコンの中からだけ開ける |

```sh
cd expense
blood test
blood build --release -o ../out/tools/expense.exe
../out/tools/expense.exe --help
python gui.py ../out/tools/expense.exe DATA_DIR 8791   # DATA_DIR に expenses.json を置く
```

2 つの操作が同時に保存すると、後の保存だけが残る。複数人で使うなら排他制御が必要になる。
