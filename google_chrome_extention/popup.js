// popup.js

function setStatus(text) {
  const statusEl = document.getElementById("status");
  statusEl.textContent = text;
}

// 「このページのURLを保存」ボタン
document.getElementById("saveUrlBtn").addEventListener("click", () => {
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    if (!tabs || tabs.length === 0) {
      setStatus("タブが取得できませんでした。");
      return;
    }

    const tab = tabs[0];
    const url = tab.url;

    // note.com 以外は保存しない
    try {
      const u = new URL(url);
      if (!u.hostname.includes("note.com")) {
        setStatus("note.com のページではありません。保存しませんでした。");
        return;
      }
    } catch (e) {
      setStatus("URL が不正です。");
      return;
    }

    // content.js に「noteの情報ちょうだい」とお願いする
    chrome.tabs.sendMessage(
      tab.id,
      { type: "GET_NOTE_META" },
      (response) => {
        if (chrome.runtime.lastError) {
          console.error(chrome.runtime.lastError);
          setStatus("コンテンツスクリプトから情報を取得できませんでした。");
          return;
        }

        if (!response || !response.ok) {
          setStatus("note の情報取得に失敗しました。");
          return;
        }

        const meta = response.meta || {};
        const nowIso = new Date().toISOString();

        // basic_demo.py が期待する形に近づけたレコード
        const record = {
          id: Date.now(), // とりあえずミリ秒タイムスタンプをIDとして使う
          text: meta.text || "",
          created_at: meta.createdAt || nowIso, // 取れなければ保存時刻で代用
          source: "note",
          author: meta.author || "",
          relation: "read",
          url: meta.url || url,
          hashtags: meta.hashtags || [],
          // おまけ情報として title / addedAt も残しておく
          title: meta.title || tab.title || "",
          addedAt: nowIso
        };

        // 既存の savedPosts に追加
        chrome.storage.local.get({ savedPosts: [] }, (data) => {
          const saved = data.savedPosts;

          // URL重複を避ける
          const already = saved.find((item) => item.url === record.url);
          if (already) {
            setStatus("すでに保存済みのURLです。");
            return;
          }

          saved.push(record);
          chrome.storage.local.set({ savedPosts: saved }, () => {
            setStatus("note記事を保存しました:\n" + record.url);
          });
        });
      }
    );
  });
});

// 「JSONをダウンロード」ボタン
document.getElementById("exportJsonBtn").addEventListener("click", () => {
  chrome.storage.local.get({ savedPosts: [] }, (data) => {
    const saved = data.savedPosts;

    if (!saved || saved.length === 0) {
      setStatus("保存された記事がありません。");
      return;
    }

    // JSON文字列に変換（sample_posts.json とほぼ同じ構造）
    const jsonStr = JSON.stringify(saved, null, 2);

    const blob = new Blob([jsonStr], { type: "application/json" });
    const url = URL.createObjectURL(blob);

    const a = document.createElement("a");
    a.href = url;
    a.download = "sample_posts.json";
    a.click();

    URL.revokeObjectURL(url);

    setStatus("sample_posts.json をダウンロードしました。");
  });
});
