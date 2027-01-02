# Mitra

Chat app: FastAPI, Groq, Gemini, SQLite and React.

## Setup

Needs Python and Node.js. Commands are for Windows Command Prompt, run from the project root.

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
copy .env.example .env
npm --prefix frontend install
```

Set `GROQ_API_KEY` and `GEMINI_API_KEY` in `.env` (free keys). Each is needed only for its own models.

Run the copy only once: it overwrites an existing `.env`.

## Run

Backend (http://localhost:8000):

```cmd
.venv\Scripts\activate.bat
python -m uvicorn backend.main:app --reload
```

Frontend (http://localhost:5173), in a second terminal:

```cmd
npm --prefix frontend run dev
```

## Test

```cmd
.venv\Scripts\activate.bat
python -m pytest
```
