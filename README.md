# TheLatestAiNews

A local-first AI news project.

This starts as a browser website with a Python backend, CORS enabled, and JSON file storage. The collection, summarizing, ranking, publishing, and email rules are intentionally easy to change later.

## Run It

```powershell
python app.py
```

Then open:

```text
http://127.0.0.1:5000
```

## Current Shape

- `app.py` runs the Python website/API with built-in CORS headers.
- `static/` contains the browser UI.
- `data/` stores local JSON files.
- `storage.py` owns file reads/writes.
- `news_rules.py` is where collection, ranking, summary, and publishing rules will evolve.

## Git

This is a git project, but no remote service provider is chosen yet.
