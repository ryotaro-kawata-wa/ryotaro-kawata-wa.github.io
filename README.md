# Ryotaro Kawata — Research CV

公開サイト: https://ryotaro-kawata-wa.github.io/

所属・学歴・研究経験・受賞・論文をまとめた英語・日本語の研究CVです。
Webページは外部ライブラリやビルド処理を使わず、`index.html` だけで表示できます。
英語本文は静的HTMLなので、JavaScriptを無効にしても読めます。
ページ上部の **EN / JA** で表示言語を切り替えられ、選択は同じブラウザーに保存されます。
`?lang=en` / `?lang=ja` 付きのURLで言語を指定して共有できます。

## 更新方法

1. `index.html` の該当するセクションを編集します。論文は `id="publications"` の一覧です。
2. 新しい論文は `<li class="paper">` を複製し、タイトル、全著者、採択先／年、リンクを更新します。`*` はequal contributionを意味します。
3. 日本語訳は各要素の `data-ja`、読み上げラベルは `data-ja-aria-label` を編集します。最終更新日も両言語で変更し、表示を確認します。
4. 下記の手順で英語1ページPDFを再生成し、HTMLとPDFを一緒に更新します。`--check` で内容が同期していることを確認します。
5. `main` に反映すると、既存のGitHub Pages設定で公開されます。Actionsの `pages build and deployment` が成功したことを確認してください。

## 就職用の英語1ページPDF

ページ上部の **Download CV (1-page PDF)** から、`assets/Ryotaro_Kawata_CV.pdf` を直接ダウンロードできます。日本語表示からも同じ英語PDFを取得できます。ダウンロードにJavaScriptや外部サービスは不要です。

PDFはA4・1ページで、研究歴、学歴、主要論文、受賞を掲載しています。研究歴は現在の役職を先に並べ、論文はWebページの順序に従ってarXiv以外の先頭5件を選びます。選んだ論文は全著者の姓・名の頭文字を掲載し、著者順と同等貢献の印を保持します。全論文・プレプリントはPDF内のリンクから参照できます。

`scripts/build_cv_pdf.py` は `index.html` の英語本文を直接読み取ります。名前、所属、期間などをPDF用に二重管理する必要はありません。Webページを更新したときは必ずPDFも再生成してください。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-pdf.txt
.venv/bin/python scripts/build_cv_pdf.py
.venv/bin/python scripts/build_cv_pdf.py --check
```

PDFの生成時にページ数、必要なテキスト、リンクを確認します。1ページに収まらない場合はエラーになり、既存のPDFを上書きしません。本文を増やしたときは、文字を過度に小さくせず、掲載内容を見直してください。再生成後はPDFの見た目も確認してください。

Webページ全体を印刷する場合は **Print full CV** ボタンを使えます。こちらは全論文を含み、1ページには制限されません。

## 論文情報

- Google Scholar: https://scholar.google.com/citations?user=MJvufWcAAAAJ&hl=en
- 各論文の会議公式ページ、OpenReview、arXiv（ページ内リンク）

会議年とarXiv公開年が異なる場合は、会議論文には会議年を使用します。引用数など頻繁に変わる指標は掲載していません。

