(function () {
  async function logClientError(payload) {
    const entry = {
      level: payload.level || "error",
      message: payload.message || "Unknown frontend error",
      source: payload.source || "browser",
      page: window.location.pathname,
      stack: payload.stack || "",
      details: payload.details || {},
    };

    try {
      await fetch("/api/client-errors", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(entry),
        keepalive: true,
      });
    } catch (_) {
      // Avoid recursive logging when the logger itself cannot reach the server.
    }
  }

  window.logClientError = logClientError;

  window.addEventListener("error", (event) => {
    logClientError({
      message: event.message,
      source: "window.error",
      stack: event.error && event.error.stack ? event.error.stack : "",
      details: {
        file: event.filename,
        line: event.lineno,
        column: event.colno,
      },
    });
  });

  window.addEventListener("unhandledrejection", (event) => {
    const reason = event.reason || {};
    logClientError({
      message: reason.message || String(reason),
      source: "unhandledrejection",
      stack: reason.stack || "",
    });
  });
})();
