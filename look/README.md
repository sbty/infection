# look

変更前後の連番 PNG を比べ、変わった区間と場所だけを取り出す CLI。**Blood 0.0.26** 用。
AI や人が見る画像を減らすために使う。画面、ゲーム、映像のどれでも、連番 PNG にすれば比べられる。

```sh
cd look
blood build --release -o ../out/tools/look.exe   # 初回は公式の image パッケージを取得する
../out/tools/look.exe BEFORE_DIR AFTER_DIR --out look-out
```

- 変化 1 件につき 1 行の JSON と、画像 1 枚を出す。
- 画像の上段は、変更前、変更後、変わった画素（白）。下段は画面全体で、場所を枠で示す。
- コマは同じファイル名どうしを比べ、名前順に 0 から数える。
- 終了コードは、変化なしが 0、変化ありが 1、比較の失敗が 2。CI の判定に使える。
- 描画の揺れは `--tolerance`（既定 2）で無視する。

動画は先に連番にする。圧縮で画素が揺れるので、`--tolerance` を上げる必要がある。

```sh
ffmpeg -i before.mp4 before/%05d.png
```

`core.blood` は入出力を持たない計算、`main.blood` は CLI。
