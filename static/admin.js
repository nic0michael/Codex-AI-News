const refreshNow = document.querySelector("#refreshNow");
const refreshResult = document.querySelector("#refreshResult");
const lastRefresh = document.querySelector("#lastRefresh");
const sourceCount = document.querySelector("#sourceCount");
const itemCount = document.querySelector("#itemCount");
const errorStatus = document.querySelector("#errorStatus");
const errors = document.querySelector("#errors");

async function loadStatus() {
  try {
    const response = await fetch("/api/status");
    if (!response.ok) {
      throw new Error("Status API request failed.");
    }
    const status = await response.json();
    renderStatus(status);
  } catch (error) {
    refreshResult.textContent = `Status failed to load: ${error.message}`;
    logFrontendError(error, "admin.loadStatus");
  }
}

refreshNow.addEventListener("click", async () => {
  refreshNow.disabled = true;
  refreshResult.textContent = "Refreshing sources...";
  const started = performance.now();
  try {
    const response = await fetch("/api/refresh", { method: "POST" });
    const payload = await response.json();
    const seconds = ((performance.now() - started) / 1000).toFixed(1);
    refreshResult.textContent = response.ok
      ? `Refresh completed in ${seconds}s.`
      : `Refresh failed in ${seconds}s: ${payload.error || "Unknown error"}`;
    if (!response.ok) {
      logFrontendError(new Error(refreshResult.textContent), "admin.refresh", payload);
    }
    renderStatus(payload.status);
  } catch (error) {
    refreshResult.textContent = `Refresh failed: ${error.message}`;
    logFrontendError(error, "admin.refresh");
  } finally {
    refreshNow.disabled = false;
  }
});

function renderStatus(status) {
  lastRefresh.textContent = formatDate(status.last_successful_refresh) || "Never";
  sourceCount.textContent = status.active_sources;
  itemCount.textContent = status.item_count;
  errorStatus.textContent = status.last_refresh_error
    ? `${status.last_refresh_error} ${formatDate(status.last_refresh_error_at) || ""}`
    : "Ready";

  const latestErrors = status.last_refresh_errors || [];
  errors.innerHTML = latestErrors.length
    ? latestErrors.map((item) => `<article class="error-row"><strong>${escapeHtml(item.source)}</strong><span>${escapeHtml(item.message)}</span></article>`).join("")
    : '<p class="empty">No source errors recorded.</p>';
}

function formatDate(value) {
  if (!value) return "";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "" : date.toLocaleString();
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

loadStatus();
