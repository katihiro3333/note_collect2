# note-meaning-map

note で読んだ記事や自分の投稿を、Chrome 拡張機能＋Python で収集し、  
SentenceTransformers で埋め込み → クラスタリング → 3D 意味マップとして可視化するための小さなツールセットです。

- Chrome 拡張：開いている note 記事の URL を JSON として保存
- Python スクリプト：
  - note API から自分の投稿を取得
  - 読んだ note をログ
  - それらを 1 つの `sample_posts.json` にまとめる
  - SentenceTransformers / scikit-learn / Plotly で 3D 意味マップを生成

---

## 構成

```text
.
├ basic_demo_all.py        # 3D 意味マップの可視化（メイン）
├ build_sample_posts.py    # 各種ソースから sample_posts.json を作る
├ fetch_from_sns.py        # note API から自分の投稿一覧を取得（任意）
├ log_note_read.py         # 任意の note 記事を 1 件ずつ「読了ログ」として追加（任意）
├ requirements.txt         # Python 依存パッケージ
├ data/
│   └ sample_posts.json    # 実験用のダミーデータ（公開用）
└ chrome-extension/
    ├ manifest.json
    ├ popup.html
    └ popup.js             # note の URL をローカルに保存する Chrome 拡張
