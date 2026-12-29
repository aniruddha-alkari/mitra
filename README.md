# Mitra

Chat app: FastAPI, Groq, SQLite and React.

## Setup

Needs Python and Node.js. Commands are for Windows PowerShell, run from the project root.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
npm --prefix frontend install
```

Set `GROQ_API_KEY` and `GROQ_MODEL` in `.env`.

Run the copy only once: it overwrites an existing `.env`.

## Run

Backend (http://localhost:8000):

```powershell
.venv\Scripts\python -m uvicorn backend.main:app --reload
```

Frontend (http://localhost:5173), in a second terminal:

```powershell
npm --prefix frontend run dev
```

## Test

```powershell
.venv\Scripts\python -m pytest
```
