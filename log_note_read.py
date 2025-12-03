# log_note_read.py
import sys
import json
from pathlib import Path
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup  # ← beautifulsoup4 が必要です

# このファイルの場所を基準に data フォルダを決める
SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / "data"
READS_PATH = DATA_DIR / "note_reads.jsonl"


def fetch_note_article(url: str) -> dict:
    """note 記事URLからタイトル＋本文テキストをざっくり取得して dict にする"""
    print(f"[log_note_read] fetching: {url}")
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()

    html = resp.text
    soup = BeautifulSoup(html, "html.parser")

    # タイトル（meta og:title が一番安定）
    og_title = soup.find("meta", property="og:title")
    if og_title and og_title.get("content"):
        title = og_title["content"].strip()
    else:
        h1 = soup.find("h1")
        title = (h1.get_text(strip=True) if h1 else url)

    # 本文（article 内の <p> をつなぐ簡易版）
    article = soup.find("article") or soup.find(class_="o-noteContent")
    if article:
        paragraphs = [p.get_text(" ", strip=True) for p in article.find_all("p")]
        body = "\n".join(paragraphs)
    else:
        body = ""

    text = f"{title}\n\n{body}"

    now = datetime.now(timezone.utc).isoformat()

    item = {
        "id": f"read-{now}",
        "source": "note",
        "author": "other",
        "relation": "read",  # ← basic_demo 側で symbol に使う
        "text": text,
        "created_at": now,
        "url": url,
        "hashtags": [],
    }

    print(f"[log_note_read] fetched title: {title}")
    return item


def append_read_item(item: dict, path: Path = READS_PATH) -> None:
    path.parent.mkdir(exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")
    print(f"[log_note_read] append 1 item to {path}")


def main():
    if len(sys.argv) < 2:
        print("Usage: python log_note_read.py <note-article-url>")
        sys.exit(1)

    url = sys.argv[1]
    item = fetch_note_article(url)
    append_read_item(item)
    print("[log_note_read] done.")


if __name__ == "__main__":
    main()
