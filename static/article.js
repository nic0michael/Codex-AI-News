const article = document.querySelector("#article");
const articleId = location.pathname.split("/").filter(Boolean).pop();

async function loadArticle() {
  try {
    const response = await fetch(`/api/articles/${encodeURIComponent(articleId)}`);
    if (!response.ok) {
      article.innerHTML = "<h1>Article not found</h1><p>The selected news item is no longer available.</p>";
      logFrontendError(new Error("Article not found"), "article.loadArticle", { articleId });
      return;
    }

    const item = await response.json();
    document.title = `${item.title} - TheLatestAiNews`;
    article.innerHTML = `
      <p class="eyebrow">${escapeHtml(item.source)} - ${formatDate(item.published_at)}</p>
      <h1>${escapeHtml(item.title)}</h1>
      <p class="summary">${escapeHtml(item.summary || item.one_liner)}</p>
      <dl class="detail-grid">
        <div><dt>Rank score</dt><dd>${item.rank_score || 0}</dd></div>
        <div><dt>Related group</dt><dd>${escapeHtml(item.related_group || "None")}</dd></div>
        <div><dt>Stored file</dt><dd>${escapeHtml(item.file_name || "Unknown")}</dd></div>
      </dl>
      ${item.url ? `<a class="button" href="${escapeAttribute(item.url)}" target="_blank" rel="noopener">Read original source</a>` : ""}
    `;
  } catch (error) {
    article.innerHTML = "<h1>Article failed to load</h1><p>Please return to the dashboard and try again.</p>";
    logFrontendError(error, "article.loadArticle", { articleId });
  }
}

function formatDate(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Unknown date" : date.toLocaleString();
}

function escapeHtml(value) {
  return String(value || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function escapeAttribute(value) {
  return escapeHtml(value).replaceAll("`", "&#096;");
}

function logFrontendError(error, source, details = {}) {
  if (window.logClientError) {
    window.logClientError({
      message: error.message || String(error),
      source,
      stack: error.stack || "",
      details,
    });
  }
}

loadArticle();
