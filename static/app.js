const briefing = document.querySelector("#briefing");
const lastRefresh = document.querySelector("#lastRefresh");
const sourceCount = document.querySelector("#sourceCount");
const topStoryCount = document.querySelector("#topStoryCount");
const errorStatus = document.querySelector("#errorStatus");
const topStories = document.querySelector("#topStories");
const allStories = document.querySelector("#allStories");
const refreshButton = document.querySelector("#refreshButton");

async function loadDashboard() {
  try {
    const [statusResponse, itemsResponse] = await Promise.all([
      fetch("/api/status"),
      fetch("/api/items"),
    ]);
    if (!statusResponse.ok || !itemsResponse.ok) {
      throw new Error("Dashboard API request failed.");
    }
    const status = await statusResponse.json();
    const items = await itemsResponse.json();

    renderStatus(status);
    renderStories(items);
  } catch (error) {
    errorStatus.textContent = `Dashboard failed to load: ${error.message}`;
    logFrontendError(error, "loadDashboard");
  }
}

refreshButton.addEventListener("click", async () => {
  refreshButton.disabled = true;
  refreshButton.textContent = "Refreshing...";
  errorStatus.textContent = "Refreshing sources...";

  try {
    const response = await fetch("/api/refresh", { method: "POST" });
    const payload = await response.json();
    if (!response.ok) {
      errorStatus.textContent = payload.error || "Refresh failed.";
      logFrontendError(new Error(errorStatus.textContent), "refresh", payload);
      return;
    }
    renderStatus(payload.status);
    renderStories(payload.items);
  } catch (error) {
    errorStatus.textContent = `Refresh failed: ${error.message}`;
    logFrontendError(error, "refresh");
  } finally {
    refreshButton.disabled = false;
    refreshButton.textContent = "Refresh";
  }
});

function renderStatus(status) {
  lastRefresh.textContent = formatDate(status.last_successful_refresh) || "Never";
  sourceCount.textContent = status.active_sources;
  topStoryCount.textContent = status.top_story_count;
  errorStatus.textContent = status.last_refresh_error
    ? `${status.last_refresh_error} ${formatDate(status.last_refresh_error_at) || ""}`
    : "Ready";
}

function renderStories(items) {
  if (!items.length) {
    briefing.textContent = "No news has been fetched yet. Sign in as admin and refresh the sources.";
    topStories.innerHTML = emptyState("No top stories yet.");
    allStories.innerHTML = emptyState("No news items yet.");
    return;
  }

  const top = items.filter((item) => item.is_top_story).slice(0, 8);
  briefing.textContent = top.length
    ? top.map((item) => item.one_liner).slice(0, 3).join(" ")
    : items[0].one_liner;

  topStories.innerHTML = top.length
    ? top.map((item) => storyCard(item, true)).join("")
    : emptyState("No qualifying top stories in the current feed.");

  allStories.innerHTML = items.map((item) => storyCard(item, false)).join("");
}

function storyCard(item, featured) {
  return `
    <article class="story ${featured ? "top-story" : ""}">
      <div class="story-main">
        <span class="source">${escapeHtml(item.source)}</span>
        <h3><a href="/article/${encodeURIComponent(item.id)}">${escapeHtml(item.title)}</a></h3>
        <p>${escapeHtml(featured ? item.summary : item.one_liner)}</p>
      </div>
      <div class="story-meta">
        <span>${formatDate(item.published_at) || "Unknown date"}</span>
        <span>Score ${item.rank_score || 0}</span>
      </div>
    </article>
  `;
}

function emptyState(message) {
  return `<p class="empty">${escapeHtml(message)}</p>`;
}

function formatDate(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleString();
}

function escapeHtml(value) {
  return String(value || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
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

loadDashboard();
