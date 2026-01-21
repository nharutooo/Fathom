document.addEventListener("DOMContentLoaded", function () {
  chrome.tabs.query({ active: true, currentWindow: true }, function (tabs) {
    const currentTab = tabs[0];
    const url = currentTab.url;
    const resultDiv = document.getElementById("result");
    const detailsLink = document.getElementById("details-link");

    // HTTP/HTTPS 以外のページは除外
    if (!url || !url.startsWith("http")) {
      resultDiv.innerHTML =
        '<div class="error-msg">このページは分析できません。</div>';
      detailsLink.classList.add("disabled");
      return;
    }

    resultDiv.innerHTML = `
        <div class="loading-container">
            <div class="spinner"></div>
            <p class="loading-text">分析中...</p>
        </div>
    `;

    const apiUrl = `http://127.0.0.1:5000/api/analyze?url=${encodeURIComponent(
      url
    )}`;

    fetch(apiUrl)
      .then((response) => {
        if (!response.ok) throw new Error("Network response was not ok");
        return response.json();
      })
      .then((data) => {
        if (data.error) {
          resultDiv.innerHTML = `<div class="error-msg">エラー: ${data.error}</div>`;
        } else {
          const site = data.site_reliability;
          const content = data.content_analysis;

          // バッジの色判定
          const getBadge = (evalText) => {
            if (evalText === "信頼")
              return { cls: "badge-trust", label: "信頼" };
            if (evalText === "注意")
              return { cls: "badge-caution", label: "注意" };
            if (evalText === "危険")
              return { cls: "badge-danger", label: "危険" };
            return { cls: "badge-none", label: "不明" };
          };

          const siteBadge = getBadge(site.evaluation);
          const contentBadge = getBadge(content.overall);

          // HTML生成（画像・動画分析は削除し、コメントを追加）
          resultDiv.innerHTML = `
                    <div class="card">
                        <div class="card-header">
                            <div class="card-title">
                                <span>🌐</span> サイト信頼性
                            </div>
                            <div class="badge ${siteBadge.cls}">
                                ${site.score}点 (${siteBadge.label})
                            </div>
                        </div>
                        <div class="comment-box">
                            ${site.comment}
                        </div>
                    </div>

                    <div class="card">
                        <div class="card-header">
                            <div class="card-title">
                                <span>📑</span> コンテンツ分析
                            </div>
                            <div class="badge ${contentBadge.cls}">
                                ${contentBadge.label}
                            </div>
                        </div>
                        <div class="comment-box">
                            ${content.comment}
                        </div>
                    </div>
                `;

          // Webアプリの詳細ページへリンク
          const reportUrl = `http://localhost:3000/result?url=${encodeURIComponent(
            url
          )}`;
          detailsLink.href = reportUrl;
        }
      })
      .catch((error) => {
        console.error("Error:", error);
        resultDiv.innerHTML = `
                <div class="error-msg">
                    サーバーに接続できません。<br>
                    バックエンドを起動してください。
                </div>
            `;
        detailsLink.classList.add("disabled");
      });
  });
});
