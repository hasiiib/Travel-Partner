# Local Development Setup

This guide describes the intended local setup. The starter app can run before database integration is completed; database setup instructions will be expanded when the schema and connection layer are committed.

## Requirements

- Python 3.10 or newer (Python 3.12 recommended).
- MySQL Community Server 8.0 or newer.
- A code editor such as VS Code.
- Git.

## 1. Clone the repository

```bash
git clone https://github.com/hasiiib/Travel-Partner.git
cd Travel-Partner
git checkout feature/local-dbms-web-app
```

## 2. Create and activate a virtual environment

Windows PowerShell:
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS / Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

## 3. Install Python dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Run the starter application

```bash
python run.py
```

Open `http://127.0.0.1:5000` in your browser. The local app should display the Travel Companion starter page.

## 5. MySQL setup

MySQL 8.0+ is mandatory for the DBMS assignment. The database name, schema import command, dedicated application account and environment variables will be documented after the schema is finalized.

Do not use the MySQL root account from the Flask application. Do not commit local passwords. A future `.env.example` will show variable names only.

## 6. Run tests

```bash
python -m unittest discover -s tests -v
```

## Troubleshooting

- If `python` is not recognized on Windows, try `py`.
- If port 5000 is occupied, stop the other process before starting the app.
- If Flask is missing, activate the virtual environment and install `requirements.txt`.
- MySQL connection steps are pending the database integration milestone.
