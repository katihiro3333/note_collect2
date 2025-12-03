# fetch_from_sns.py

import json
import time
from pathlib import Path
from typing import List, Dict

import requests

# このファイルが置かれているフォルダを基準に data フォルダを見る
SCRIPT_DIR = Path(__file__).resolve().parent
DATA_PATH = SCRIPT_DIR / "data" / "my_note_posts.json"

NOTE_USERNAME = "your_user_data"  # ← 自分のnoteユーザー名
BASE_URL = "https://note.com/api/v2/creators"


def fetch_from_note(
    username: str,
    max_pages: int = 5,
    sleep_sec: float = 1.5,
) -> List[Dict]:
    posts: List[Dict] = []

    for page in range(1, max_pages + 1):
        url = f"{BASE_URL}/{username}/contents"
        params = {"kind": "note", "page": page}

        print(f"[note] fetching page {page} ...")
        resp = requests.get(url, params=params, timeout=10)
        if resp.status_code != 200:
            print(f"  -> status {resp.status_code}, stop")
            break

        data = resp.json()
        contents = data.get("data", {}).get("contents", [])

        if not contents:
            print(f"  -> empty contents, break at page {page}")
            break

        for item in contents:
            if item.get("status") != "published":
                continue

            post_id = item.get("id") or item.get("key")
            title = item.get("name", "")
            url_note = item.get("noteUrl", "")
            published_at = item.get("publishAt", "")

            posts.append(
                {
                    "id": post_id,
                    "text": title,
                    "created_at": published_at,
                    "url": url_note,
                    "like_count": item.get("likeCount", 0),
                    "hashtags": [
                        h.get("hashtag", {}).get("name")
                        for h in item.get("hashtags", [])
                        if isinstance(h, dict)
                    ],
                }
            )

        time.sleep(sleep_sec)

    print(f"[note] collected {len(posts)} posts")
    return posts


def save_posts(posts: List[Dict], path: Path = DATA_PATH) -> None:
    path.parent.mkdir(exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(posts, f, ensure_ascii=False, indent=2)
    print(f"saved {len(posts)} posts to {path}")


def main():
    posts = fetch_from_note(NOTE_USERNAME)
    save_posts(posts)


if __name__ == "__main__":
    main()
