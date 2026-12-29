# BriefReady

**Clarify before you create.** BriefReady turns a client's informal message into clear requirements,
a project brief, a checklist and questions to send back. No login or signup.

**Live app:** https://briefready-ywz9.onrender.com/ (free hosting: the first load can take a minute)

## Try it in one minute

1. Open the app, click **Try sample**, then **Analyse request**.
2. Review the Confirmed, Unclear and Missing findings.
3. Open **Project brief** and generate the brief.
4. Paste a client reply such as `Actually, remove the blog.` and click **Update analysis**.

## Features

- **Analysis:** Confirmed, Unclear and Missing findings with the client's exact words; vague-word,
  contradiction and dependency detection; filters and counts.
- **Workspace:** editable brief, checklist with statuses and notes, and questions grouped by priority.
- **Clarification loop:** paste replies, see what changed, see which questions are Resolved or
  Still open, and undo an update.
- **Chat and email threads:** WhatsApp exports and `From:` / `Date:` email threads, a
  **Who is the client?** picker, late-change flags and requirement history.
- **Export:** PDF (including Telugu and Hindi), Markdown, plain text, and an editable WhatsApp or
  email message.
- **Reliability:** input validation, retry on errors, and edits that survive a page reload.

## Run it locally

You need **Git**, **Python 3.12 or newer**, **Node.js 22** and a free
[Groq API key](https://console.groq.com/keys).

### 1. Clone

```bash
git clone https://github.com/swetchakrish4-ctrl/brief.git
cd brief
```

### 2. Create `backend/.env`

```env
AI_PROVIDER=groq
AI_API_KEY=your_groq_key_here
AI_MODEL=openai/gpt-oss-120b
CORS_ORIGINS=http://localhost:5173
```

### 3. Start the backend

Windows (PowerShell):

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --port 8000
```

Mac or Linux:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --port 8000
```

Check http://localhost:8000/api/health. It should show `"ai_configured": true`.

### 4. Start the frontend (second terminal, from the `brief` folder)

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

## Run with Docker

One container serves both the app and the API. Create `backend/.env` first, then from the `brief` folder:

```bash
docker build -t briefready .
docker run -p 8000:8000 --env-file backend/.env briefready
```

Open http://localhost:8000.

## Deploy on Render

Create a **Web Service** from this repository with the **Docker** runtime (see `render.yaml`).
Set `AI_PROVIDER`, `AI_API_KEY` and `AI_MODEL` in the service's environment variables.

## Tests

With the backend virtual environment active:

```bash
cd backend
python -m pytest -q
```

## Architecture

| Layer | Technology | Role |
|---|---|---|
| Frontend | React 18, Vite, custom CSS, jsPDF, html2canvas | Input, results, editing, export |
| Backend | FastAPI, Pydantic v2 | Validation, API, rule-based checks |
| AI | Groq, `openai/gpt-oss-120b` | Requirement analysis and drafting |
| Deployment | Docker on Render | Serves the app and API from one URL |

The model's output is validated against a schema, and its quotes are checked against the client's
text. Rule-based code then handles vague words, contradictions, removed features and changed values.
No model was trained or fine-tuned, and there is no database.

```
backend/app/api        routes
backend/app/services   AI provider, analysis pipeline, rule checks
backend/app/schemas    request and response models
backend/tests          automated tests
frontend/src           components, utils, styles
```

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Status and configuration |
| POST | `/api/analyze` | `request_text`, optional `client_name` |
| POST | `/api/generate-brief` | Project brief from an analysis |
| POST | `/api/generate-questions` | Client questions from an analysis |

## Privacy

Don't paste confidential information you aren't allowed to share: the text is sent to the AI
provider for analysis. Drafts are stored in your browser tab, not in a database.

## Known limitations

- AI output is a draft. Check it before sending anything to a client.
- Thread, removal and answer detection match common wording and can miss unusual phrasing.
- Drafts are lost when the browser tab closes.
- The free AI tier limits how many requests can run per minute.

## Roadmap

- Better detection of reworded changes across long conversations.
- Attachments and uploaded documents as input.
- Saved projects that can be reopened later.
- Feedback from freelancers and student teams.