# basic_demo.py
# note / 読んだnote を 2D/3Dマップ＋クラスタ要約付きで可視化する版

from pathlib import Path
import json

import numpy as np
import pandas as pd
import plotly.express as px
from sentence_transformers import SentenceTransformer
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans

# =========================
#  パス設定
# =========================

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_PATH = SCRIPT_DIR / "data" / "sample_posts.json"

# =========================
#  埋め込みモデル設定
# =========================

EMBED_MODEL_NAME = "intfloat/multilingual-e5-small"
_model = None


def get_embedding_model():
    global _model
    if _model is None:
        print(f"Loading embedding model: {EMBED_MODEL_NAME}")
        _model = SentenceTransformer(EMBED_MODEL_NAME)
    return _model


# =========================
#  データ読み込み
# =========================

def load_posts_from_file(path: Path):
    print(f"[load_posts_from_file] loading from: {path}")

    if not path.exists():
        raise FileNotFoundError(f"{path} が見つかりません")

    with path.open("r", encoding="utf-8") as f:
        raw = json.load(f)

    posts = []
    for i, item in enumerate(raw):
        posts.append(
            {
                "id": item.get("id", i),
                "text": item.get("text", ""),
                "created_at": item.get("created_at", ""),
                "source": item.get("source", "note"),
                "author": item.get("author", "self"),
                "relation": item.get("relation", "posted"),
                "url": item.get("url", ""),
                "hashtags": item.get("hashtags", []),
            }
        )
    return posts


# =========================
#  埋め込み生成
# =========================

def build_embeddings(posts) -> np.ndarray:
    """
    posts: {"text": "..."} を含む dict のリスト
    return: shape = (N, D) の埋め込みベクトル
    """
    model = get_embedding_model()
    texts = [p["text"] for p in posts]

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=True,
    )
    return embeddings  # shape = (N, D)


# =========================
#  クラスタ＆レイアウト
# =========================

def cluster_and_layout(embeddings: np.ndarray, n_clusters: int = 8, dim: int = 2):
    """
    埋め込みから dim次元の座標 + クラスタID を作る版。

    - n_samples <= dim のときは PCA を使わずに安全に並べる
    - n_samples > dim なら PCA で dim次元に圧縮
    - KMeans で「意味の島」を最大 n_clusters 個に分割
    """
    if dim not in (2, 3):
        raise ValueError("dim は 2 または 3 を指定してください")

    n_samples, n_features = embeddings.shape
    print(f"[cluster_and_layout] n_samples={n_samples}, n_features={n_features}, dim={dim}")

    if n_samples == 0:
        raise ValueError("No embeddings to cluster / layout.")

    # --- データがごく少ないときはPCAせずに整列 ---
    if n_samples <= dim:
        coords = np.zeros((n_samples, dim), dtype=float)
        coords[:, 0] = np.arange(n_samples, dtype=float)  # x=0,1,...
        labels = np.zeros(n_samples, dtype=int)
        print("[cluster_and_layout] using simple layout (n_samples <= dim)")
        return coords, labels

    # --- PCAで dim次元に落とす ---
    n_components = min(dim, n_samples, n_features)
    pca = PCA(n_components=n_components)
    coords_low = pca.fit_transform(embeddings)

    # 必要なら0詰め（n_components < dim のとき）
    coords = np.zeros((n_samples, dim), dtype=float)
    coords[:, :n_components] = coords_low[:, :n_components]

    # --- 正規化（描画しやすくするため） ---
    max_abs = np.max(np.abs(coords))
    if max_abs > 0:
        coords = coords / max_abs

    # --- クラスタリング ---
    n_clusters = min(n_clusters, n_samples)
    if n_clusters <= 1:
        labels = np.zeros(n_samples, dtype=int)
        print("[cluster_and_layout] using single cluster (n_clusters <= 1)")
    else:
        print(f"[cluster_and_layout] running KMeans with n_clusters={n_clusters}")
        # sklearn が古い場合は n_init=10 にする
        kmeans = KMeans(n_clusters=n_clusters, n_init="auto")
        labels = kmeans.fit_predict(embeddings)

    return coords, labels


# =========================
#  メイン
# =========================

def main():
    print(f"[main] loading posts from: {DATA_PATH}")
    posts = load_posts_from_file(DATA_PATH)
    if not posts:
        print("[main] posts is empty. 終了します。")
        return

    print(f"[main] {len(posts)} posts loaded.")

    # 埋め込み生成
    embeddings = build_embeddings(posts)

    # ★ ここで 2D / 3D を選ぶ
    USE_3D = True  # ← 3Dで見たければ True, 2Dなら False

    if USE_3D:
        coords, labels = cluster_and_layout(embeddings, n_clusters=8, dim=3)
    else:
        coords, labels = cluster_and_layout(embeddings, n_clusters=8, dim=2)

    # DataFrame にまとめる
    df = pd.DataFrame(posts)
    if USE_3D:
        df["x"] = coords[:, 0]
        df["y"] = coords[:, 1]
        df["z"] = coords[:, 2]
    else:
        df["x"] = coords[:, 0]
        df["y"] = coords[:, 1]

    df["cluster"] = labels

    # ---------- クラスタ要約表示 ----------
    print("\n[summary] cluster size:")
    print(df["cluster"].value_counts().sort_index())

    for cid in sorted(df["cluster"].unique()):
        sub = df[df["cluster"] == cid]
        print(f"\n=== Cluster {cid} ({len(sub)} posts) ===")
        for text in sub["text"].head(3):
            print("  -", text[:80])

    # ---------- 図の生成 ----------
    print("\n[main] building plot...")

    if USE_3D:
        fig = px.scatter_3d(
            df,
            x="x",
            y="y",
            z="z",
            color="cluster",
            symbol="relation",
            hover_name="text",
            hover_data=["created_at", "source", "author", "relation", "url"],
        )
        out_path = SCRIPT_DIR / "map_3d.html"
    else:
        fig = px.scatter(
            df,
            x="x",
            y="y",
            color="cluster",
            symbol="relation",
            hover_name="text",
            hover_data=["created_at", "source", "author", "relation", "url"],
        )
        out_path = SCRIPT_DIR / "map_2d.html"

    fig.write_html(out_path, auto_open=True)
    print(f"[main] map saved to {out_path}")


if __name__ == "__main__":
    main()

