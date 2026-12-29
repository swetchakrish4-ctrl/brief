# BriefReady

Clarify before you create. Paste a client's message and get Confirmed, Unclear and Missing
requirements, an editable brief, a checklist and questions to send back. No login.

## Features
- Exact-quote evidence, vague-word, contradiction and dependency detection
- Editable brief, checklist and prioritised questions
- Clarification loop: paste replies, see what changed, Resolved / Still open, Undo
- WhatsApp and email threads, "Who is the client?", late-change flags
- PDF (including Telugu and Hindi), Markdown, text, WhatsApp/email message
- Edits survive a page reload in the same tab

## Run locally
Needs Python 3.12 or newer, Node.js 22 and a free Groq API key.

Create `backend/.env`:

    AI_PROVIDER=groq
    AI_API_KEY=your_key
    AI_MODEL=openai/gpt-oss-120b
    CORS_ORIGINS=http://localhost:5173

Backend:

    cd backend
    python -m venv .venv
    .venv\Scripts\activate        # Mac/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    python -m uvicorn app.main:app --port 8000

Frontend (second terminal):

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173.

## Docker (also used for Render)

    docker build -t briefready .
    docker run -p 8000:8000 --env-file backend/.env briefready

Open http://localhost:8000. On Render, choose the Docker runtime and set the variables above.

## Tests

    cd backend
    python -m pytest -q

## API
- `GET /api/health`
- `POST /api/analyze` — `request_text`, optional `client_name`
- `POST /api/generate-brief`
- `POST /api/generate-questions`

## Structure
`backend/app` (FastAPI, Pydantic, AI provider, rule checks), `backend/tests`, `frontend/src` (React, Vite).

## Limitations
- AI output is a draft; check it before sending.
- Thread, removal and answer detection match common wording and can miss unusual phrasing.
- Drafts are kept per browser tab and are lost when the tab closes.
- The free AI tier limits how many requests can run per minute.
