# Personal Expense Tracker

A lightweight expense management application built with Python, Flask, and SQLite that enables users to record, categorize, and review personal expenses through both a web dashboard and a command-line interface (CLI).

## Key Features
- **Dual-Mode Tracking:** Manage expenses via a browser-based Flask web interface (`app.py`) or a terminal-based CLI script (`main.py`).
- **Persistent Storage:** Stores structured expense records in an SQLite database (`expenses.db`) for the web app and flat-file storage (`expenses.txt`) for CLI operations.
- **Category & Total Summaries:** Organizes spending by category and calculates overall expenditure for quick budget tracking.
- **Input Validation:** Handles missing storage files gracefully and sanitizes user inputs to prevent malformed records.

## Tech Stack
- **Backend:** Python, Flask
- **Database & Storage:** SQLite (`sqlite3`), File I/O (`.txt`)
- **Frontend:** HTML, Jinja2 Templates

## Project Structure
├── app.py              # Flask web server and SQLite CRUD operations
├── main.py             # Command-line expense tracker
├── templates/          # HTML templates for the web interface
├── expenses.db         # Local SQLite database (ignored in Git)
├── expenses.txt        # Local CLI expense log (ignored in Git)
└── .gitignore          # Excludes venv and local data files
