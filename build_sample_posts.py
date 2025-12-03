# build_sample_posts.py

import json
from pathlib import Path
from datetime import datetime

# このスクリプトの場所を基準に data フォルダを決める
SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / "data"

MY_NOTE_PATH = DATA_DIR / "my_note_posts.json"
READS_PATH = DATA_DIR / "note_reads.jsonl"
OUTPUT_PATH = DATA_DIR / "sample_posts.json"

# Chrome拡張が出力するファイル（例: note_urls(4).json, note_urls.json など）
EXT_URLS_GLOB = "note_urls*.json"


def load_my_notes():
    """fetch_from_sns.py が出力した my_note_posts.json を読み込む"""
    if not MY_NOTE_PATH.exists():
        print(f"[load_my_notes] {MY_NOTE_PATH} がありません（0件）")
        return []

    with MY_NOTE_PATH.open("r", encoding="utf-8") as f:
        raw = json.load(f)

    posts = []
    for i, item in enumerate(raw):
        posts.append(
            {
                "id": item.get("id", f"mine-{i}"),
                "source": "note",
                "author": "self",
                "relation": "posted",
                "text": item.get("text") or item.get("title", ""),
                "created_at": item.get("created_at", ""),
                "url": item.get("url", ""),
                "hashtags": item.get("hashtags", []),
            }
        )
    print(f"[load_my_notes] loaded {len(posts)} posts")
    return posts


def load_reads():
    """log_note_read.py が追記した note_reads.jsonl を読み込む"""
    if not READS_PATH.exists():
        print(f"[load_reads] {READS_PATH} がありません（0件）")
        return []

    posts = []
    with READS_PATH.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            item = json.loads(line)
            posts.append(item)

    print(f"[load_reads] loaded {len(posts)} posts from note_reads.jsonl")
    return posts


def load_ext_note_urls():
    """
    Chrome拡張が出力した note_urls*.json を読み込んで、
    sample_posts と同じ形式に変換する。

    期待する JSON 形式:
    [
      {"addedAt": "...", "title": "...", "url": "..."},
      ...
    ]
    """
    posts = []

    print(f"[load_ext_note_urls] searching in {DATA_DIR} pattern={EXT_URLS_GLOB}")
    for path in DATA_DIR.glob(EXT_URLS_GLOB):
        print(f"[load_ext_note_urls] loading {path}")
        with path.open("r", encoding="utf-8") as f:
            raw = json.load(f)

        for i, item in enumerate(raw):
            added_at = item.get("addedAt", "")
            title = item.get("title", "")
            url = item.get("url", "")

            text = title  # いまはタイトルだけ。必要なら本文も拡張側で足す

            posts.append(
                {
                    "id": item.get("id", f"ext-{path.name}-{i}"),
                    "source": "note",       # note 由来
                    "author": "other",      # 自分以外
                    "relation": "read",     # 読んだ記事として扱う
                    "text": text,
                    "created_at": added_at,
                    "url": url,
                    "hashtags": [],
                }
            )

    print(f"[load_ext_note_urls] collected {len(posts)} posts from extension files")
    return posts


def main():
    print(f"[main] DATA_DIR = {DATA_DIR}")

    my_notes = load_my_notes()         # 自分の note 投稿
    reads = load_reads()               # log_note_read.py で記録した「読んだ note」
    ext_reads = load_ext_note_urls()   # Chrome拡張が拾った note 一覧

    print(f"[main] counts: my_notes={len(my_notes)}, reads={len(reads)}, ext_reads={len(ext_reads)}")

    # ぜんぶまとめる
    all_posts = my_notes + reads + ext_reads

    # created_at が無いものには一応現在時刻を入れておく
    now_str = datetime.utcnow().isoformat()
    for p in all_posts:
        p.setdefault("created_at", now_str)

    OUTPUT_PATH.parent.mkdir(exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        json.dump(all_posts, f, ensure_ascii=False, indent=2)

    print(f"[main] saved {len(all_posts)} posts to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
