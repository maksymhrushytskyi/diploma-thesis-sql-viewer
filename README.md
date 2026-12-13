# SQL Viewer — SQLite client with natural-language queries

[![tests](https://github.com/maksymhrushytskyi/diploma-thesis-sql-viewer/actions/workflows/tests.yml/badge.svg)](https://github.com/maksymhrushytskyi/diploma-thesis-sql-viewer/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

A desktop application (PyQt6) for browsing SQLite databases. Ask a question in plain
Ukrainian or English, and a large language model turns it into SQL against the real
database schema. Developed as part of my diploma thesis.

> 🇺🇦 Українська інструкція користувача: [docs/Readme_UA.pdf](docs/Readme_UA.pdf)

## Features

- **Natural language → SQL.** The schema of the open database is sent to the LLM together
  with the question; the answer is cleaned and executed.
- **Request validation.** A fast local check filters out greetings and noise; the LLM is
  asked only when the check is unsure.
- **Voice input** (Google Web Speech API, `uk-UA`).
- **Users and permissions.** Login with salted PBKDF2 password hashes, admin / user roles,
  per-table SELECT / INSERT / UPDATE / DELETE rights. Every statement in a multi-statement
  query is checked.
- **History and favorites** per user, with named bookmarks.
- **Export** of results to PDF, Word and Excel, with an LLM-suggested file name.
- **Safe execution.** Multi-statement scripts run in one transaction and roll back on error;
  errors are shown to the user instead of an empty table.

## Quick start

```bash
git clone https://github.com/maksymhrushytskyi/diploma-thesis-sql-viewer.git
cd diploma-thesis-sql-viewer

python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux / macOS

pip install -r requirements.txt
python main.py                 # or: python -m sql_viewer
```

On first launch an admin account is created: **`admin` / `admin123`**.
Set the `SQL_VIEWER_ADMIN_PASSWORD` environment variable before the first launch to choose
another password. A demo database `data/project_management.db` (projects, employees,
departments, tasks, vehicles) opens by default.

> Voice input needs a microphone and PyAudio. If PyAudio fails to install, the rest of the
> app still works without it.

## Architecture

```mermaid
flowchart LR
    UI["ui/<br/>PyQt6 windows"] --> SEC["security/<br/>auth, permissions"]
    UI --> DB["db/<br/>SQLite access"]
    UI --> AI["ai/<br/>Text-to-SQL"]
    UI --> EXP["export/<br/>PDF · DOCX · XLSX"]
    UI --> VOICE["voice/<br/>speech input"]
    SEC --> STORE["storage/<br/>users, favorites, history"]
    AI --> LLM(("LLM"))
```

The UI only wires things together. All logic lives in modules without Qt imports,
so it is covered by unit tests that run without a display, an LLM or a microphone.

```
sql_viewer/
├── app.py                 # entry point: storage setup → login → main window
├── config.py              # paths, defaults, environment variables
├── models.py              # dataclasses: User, Column, QueryResult, TableData…
├── ai/
│   ├── client.py          # single wrapper around the LLM provider
│   ├── prompts.py         # prompt templates
│   ├── sql_generator.py   # schema → prompt → cleaned SQL, request validation
│   └── filenames.py       # export file names
├── db/sqlite_service.py   # tables, schema, transactional execution
├── security/
│   ├── passwords.py       # PBKDF2-SHA256 hashing
│   └── permissions.py     # statement parsing, per-table access checks
├── storage/
│   ├── user_store.py      # users, preferences, favorites, permissions
│   └── history.py         # per-user JSON query history
├── export/                # pdf.py, word.py, excel.py
├── voice/speech.py
└── ui/                    # login_dialog, main_window, query_list_panel, results_table
tests/                     # pytest suite
data/                      # demo database; runtime files are created here
docs/                      # user manual (UA)
```

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `SQL_VIEWER_DATA_DIR` | `./data` | Where the user database and history are stored |
| `SQL_VIEWER_ADMIN_PASSWORD` | `admin123` | Password of the admin created on first launch |
| `SQL_VIEWER_AI_MODEL` | `gpt-4` | Model name passed to the LLM client |

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The suite covers password hashing, permission parsing, the user store, history,
transactional execution, SQL cleaning and validation (with a fake LLM), and all three
exporters. It runs on every push via GitHub Actions on Python 3.10–3.13.

## Limitations

- The LLM is reached through [g4f](https://github.com/xtekky/gpt4free), which relies on
  unofficial providers and can be unstable. Switching to an official API only requires
  changing `sql_viewer/ai/client.py`.
- Permission checks use a lightweight parser that looks at the first table of each
  statement; it is not a full SQL grammar.
- LLM and voice calls run on the UI thread, so the window waits until they finish.

## License

[MIT](LICENSE) © Maksym Hrushytskyi
