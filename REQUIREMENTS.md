# Project Requirement Specification

## Next phase requirements

1. we will add a SQLite database call the database: AI-LLM-News

2. we also want a field: attive for sources and a default value: true

3. we want to  take files in data/ folder and move that to this database

4. we will move the user userid and passwords into this database in a table: credentials

5. create the admin user in this database table as userId: admin and password: admin

6. create tables for blacklist: blacklist and sources: sources  and articles:articles(keep the article content here)

7. keep hard-coded files for now

8. we want to move the backend code in a project root folder backend/

9. we want to move the frontend code in a project root folder frontend/

10. we also want a search box default value empty

11. this searchbox should alow the user filter articles being retrieved

12. download content only from active sources

## 1. Purpose

This project is a browser-based web app that reads trusted news sources about AI and LLMs, then displays the latest items in a prioritized summary.

The purpose of the project is to help the user stay informed about important AI news without manually checking many different sources.

The project is useful when it consistently surfaces relevant, high-quality news from the best available sources and presents it in a way that is quick to understand.

## 2. Audience

The primary audience is the project owner and administrator. The administrator user ID is `admin`.

The app may also be used by whoever hosts or maintains the application.

The audience is very technical and is expected to understand AI tools, LLM news, recent model developments, APIs, benchmarks, and technical product announcements.

The audience mainly wants quick summaries of important AI tools, LLM news, and recent developments, with links or "read more" options for opening the original source articles.

## 3. Core Features

The first version should fetch AI and LLM news, then show the results in the browser.

The app should not use a database. If any data needs to be retained, it should be stored in files.

The app should provide a refresh button so the administrator can manually fetch the latest news.

Articles should be prioritized so the most important stories are shown first.

The app should summarize the top stories. Other stories can be displayed with links to the original source articles.

The first version should not include search, filtering, saved articles, dismissed articles, or read/unread article tracking.

## 4. News Sources

The app should initially fetch news from a maintained file that lists trusted AI and LLM news sources.

The initial source list should focus on official sources and top AI providers. Recommended starting sources:

- OpenAI News
- Anthropic Newsroom
- Google DeepMind Blog
- Meta AI News
- Microsoft Official Blog

The source list should be maintained in one file so sources can be added, removed, or adjusted without changing the main application logic.

The project should also support a blacklist file. The blacklist should start empty and can later be used to exclude unwanted sources.

## 5. Update Frequency

The app should fetch news when the administrator clicks the refresh button.

The app should also refresh automatically in the background every two hours.

Articles from the last 24 hours should be treated as the latest news.

Top articles may include items from the last seven days when they are still important. Older top articles should be sorted by date.

The app should show the last successful refresh time.

If fetching news fails, the app should keep showing the previous news results and display an error message with the time of the failed refresh attempt.

## 6. AI Behavior

Version 1 should use local, rule-based summarization and ranking rather than paid APIs or external AI services.

The summarization approach should be simple and practical for the first version. It may extract article titles, descriptions, metadata, and key text from feeds or source pages to create concise summaries.

Each qualifying top story should include a summary of the article content.

Related articles should be grouped when they cover the same topic or development.

Articles should be ranked automatically using these rules:

- Newer articles rank higher.
- Trusted sources rank higher.
- AI and LLM articles rank higher.
- Articles mentioned by multiple sources rank higher.

The app should show a one-line summary for all news items and a fuller summary for each qualifying top article.

## 7. Interface

The interface should support both an administrator dashboard and a public news page.

The top of the page should show the latest prioritized summary, a refresh button for the administrator, the last successful refresh time, any current error status, and the number of active sources.

The main page should display news items as links. Selecting a news item should open a subsequent article page with more detail, including the summary and a link to the original source article.

Top stories should be visually emphasized so they are easy to distinguish from normal stories. They should appear before lower-priority items and may use stronger headings, clearer spacing, or priority labels.

The interface should feel like a dashboard: clear, technical, scannable, and focused on fast understanding.

The app should include these pages and corresponding files:

- Home page for the public news dashboard
- Article detail page for individual news items
- Admin login page
- Admin dashboard page
- Admin refresh action page or endpoint

## 8. Data Storage

The project should not use a database.

Fetched and processed news data should be written to files.

The initial storage files should include:

- `blackList.json` for excluded sources or blocked items
- Sequentially numbered news content files for fetched and processed news items
- `config.yaml` for user, administrator, source, refresh, and app configuration

News items should be written into separate files with sequentially numbered file names.

Expired files should be deleted by date.

Fetched news files should be retained for up to 30 days.

## 9. Non-Functional Requirements

The app should complete a refresh within 30 seconds when sources are available and responding normally.

If one source fails, the app should handle the error with try/catch-style error handling, continue processing the remaining sources, and report the failed source without stopping the full refresh.

Public home and news pages should be viewable without authentication.

Administrator pages should require a user ID and password.

The default administrator credentials should be stored in `config.yaml`:

- User ID: `admin`
- Password: `admin`

There are no specific deployment or cost constraints at this stage.

Success criteria:

- Refresh finishes within 30 seconds.
- If one source fails, the app still loads other sources.
- Public pages open without login.
- Admin pages require login.
- Top stories show summaries.

## 10. Out of Scope

Version 1 should not include administrator pages for adding sources.

Version 1 should not include administrator pages for adding or managing other administrator users.

Version 1 should not include user registration or multiple user accounts.

Version 1 should not include comments, likes, sharing features, newsletters, email alerts, or notifications.

Version 1 should not include advanced search or filtering.

Version 1 should not depend on paid APIs or external AI services unless those are explicitly added in a later version.

REST APIs, Swagger documentation, and database storage are planned for a later version and are out of scope for version 1.

## 11. Tech Stack

The backend should be written in Python.

The backend web framework should be Flask, unless a later requirement makes another Python framework more appropriate.

The first version should use a simple frontend built with HTML, CSS, and JavaScript served by Flask. Angular can be reconsidered later if the frontend becomes large enough to justify it.

The app should be runnable locally with shell scripts:

- `start.sh` to start the application
- `stop.sh` to stop the application

The local application should run at:

```text
http://localhost:8088
```

Docker support is out of scope for the initial version.
