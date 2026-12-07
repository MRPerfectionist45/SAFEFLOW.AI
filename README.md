# SAFEFLOW.AI

An AI-powered crowd monitoring and analytics platform.

## Stage 1: Project foundation

Current foundation:
- FastAPI application
- SQLite database connection through SQLAlchemy
- Environment-based configuration
- Application logging
- Health-check API

## Requirements
- Python 3.12 recommended
- Windows, macOS, or Linux

## Windows setup (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

If PowerShell blocks activation, run this once in the current terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Verify

Open:
- http://127.0.0.1:8000/
- http://127.0.0.1:8000/api/v1/health
- http://127.0.0.1:8000/docs

The SQLite database is created at `data/safeflow.db` when the application starts.

## Project structure

```text
SAFEFLOW.AI/
├── app/
│   ├── api/
│   │   ├── __init__.py
│   │   └── health.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   └── logging_config.py
│   ├── db/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   └── database.py
│   ├── __init__.py
│   └── main.py
├── data/
├── logs/
├── tests/
│   └── test_health.py
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```
