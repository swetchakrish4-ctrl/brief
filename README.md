# BriefReady

**Clarify before you create.**

BriefReady is an AI-powered project requirement analysis and clarification platform that helps freelancers, independent developers, small teams and agencies understand exactly what their clients expect before starting a project. It turns vague client messages into structured, evidence-backed and editable project briefs, deliverables checklists and prioritised clarification questions.

- **Team:** VMAX
- **Hackathon:** CodeUnited India 2026 — Round 2

---

## Problem statement

Clients frequently communicate project requirements through vague emails, WhatsApp messages, chat conversations and informal descriptions. Those messages often contain unclear expectations, vague descriptions, missing information, undefined deadlines, ambiguous deliverables, unspecified technical requirements, conflicting statements and unclear responsibilities.

BriefReady does not merely summarise a client message. It distinguishes between:

1. What the client explicitly requested.
2. What the client mentioned but did not adequately explain.
3. What information is missing.
4. What decisions must be clarified before development.
5. What deliverables can reasonably be derived from confirmed requirements.

It then generates a structured project brief, a deliverables checklist, prioritised client clarification questions, suggested acceptance criteria and a clear list of assumptions and dependencies.

The application never invents client requirements or presents assumptions as confirmed facts.

---

## Target users

- Freelancers
- Independent software developers
- Small software development teams
- Web development agencies
- UI/UX designers
- Project managers
- Consultants
- Small businesses working with external developers

The interface is designed to be simple enough for a non-technical freelancer to use. No technical knowledge should be required to understand the results.

---

## Main features

- Paste a client's project request and analyse it with a real AI provider.
- Classifies extracted requirements as **Confirmed**, **Unclear** or **Missing**.
- Shows exact source wording for confirmed and unclear findings so the user can verify the AI's interpretation.
- Explicit notice for missing information when no supporting quote exists.
- Dedicated vague-language detection using a hybrid of rule-based patterns and AI contextual analysis.
- Potential contradiction detection with suggested clarification questions.
- Project dependency identification.
- Structured, editable project brief with ten sections.
- Editable deliverables checklist with status and source classification.
- Prioritised client questions grouped into high, medium and low priority.
- Copy and download outputs as Markdown or plain text.
- Browser-side session persistence so edits survive a page refresh during the active session.
- No registration or sign-in required.

---

## Technology stack

### Frontend

- React 18.3.1
- Vite 6.0.0
- JavaScript
- HTML5
- CSS3
- Lucide React icons

### Backend

- Python 3.14
- FastAPI 0.135.1
- Pydantic 2.12.5
- Pydantic Settings 2.15.0
- Uvicorn 0.42.0
- HTTPX 0.28.1

### AI

- Provider-independent LLM integration.
- Configurable through environment variables.
- Supports `openai`, `groq`, `openrouter`, `gemini`, `ollama` and `custom`.
- API keys live on the backend only. They are never exposed in frontend code or the repository.
- A clearly labelled development fallback engine can be used for local development when no AI provider is configured.

### Deployment

- Frontend: Vercel
- Backend: Render

### Version control

- Git
- GitHub

---

## Architecture overview

```
User
  │
  ▼
┌─────────────────────────────────────────────────────────────┐
│                      BriefReady                              │
│  Frontend (React + Vite) served on Vercel                  │
└─────────────────────────────────────────────────────────────┘
  │                              ▲
  │  JSON over HTTPS             │  JSON over HTTPS
  ▼                              │
┌─────────────────────────────────────────────────────────────┐
│  Backend (FastAPI + Uvicorn) on Render                     │
│                                                             │
│  API routes                                                 │
│   • GET  /api/health                                       │
│   • POST /api/analyze                                      │
│   • POST /api/generate-brief                               │
│   • POST /api/generate-questions                           │
│                                                             │
│  App layer                                                  │
│   • Request validation                                      │
│   • AI provider integration (HTTPX)                         │
│   • Structured prompts                                      │
│   • Pydantic response schemas                               │
│   • Evidence validation                                     │
│   • Rule-based post-processing (vague language,            │
│     contradictions, deadlines, dependencies)               │
│   • Development fallback engine (when enabled)             │
└─────────────────────────────────────────────────────────────┘
  │
  ▼
AI provider
(openai | groq | openrouter | gemini | ollama | custom)
```

Mermaid architecture diagram:

```mermaid
flowchart TD
    User((User)) -->|Paste request| FE[Frontend: React + Vite on Vercel]
    FE -->|POST /api/analyze| BE[Backend: FastAPI + Uvicorn on Render]
    BE -->|Validate input| Val[Request validation]
    Val -->|Construct prompt| Prompt[AI prompt builder]
    Prompt -->|Async HTTP call| AI[AI provider: OpenAI, Groq, OpenRouter, Gemini, Ollama, Custom]
    AI -->|JSON response| BE
    BE -->|Validate + post-process| Proc[Evidence validation, vague language, contradictions, dependencies, deadlines, IDs]
    BE -->|Structured analysis| FE
    FE -->|Review + edit| User
    FE -->|POST /api/generate-brief| BE
    FE -->|POST /api/generate-questions| BE
    BE -->|Editable brief, checklist, questions| FE
    FE -->|Copy / download Markdown or text| User
```

The frontend never calls the AI provider directly. All AI traffic passes through the backend so API keys stay server-side.

---

## Folder structure

```
briefready/
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── services/
│   │   ├── styles/
│   │   ├── utils/
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── .env.example
│   └── .gitignore
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── api/
│   │   ├── services/
│   │   ├── schemas/
│   │   ├── prompts/
│   │   └── utils/
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── README.md
├── .gitignore
├── vercel.json
└── render.yaml
```

---

## Installation instructions

### Prerequisites

- Node.js 24.x and npm 11.x for the frontend.
- Python 3.14 and pip for the backend.
- A real AI provider API key for live AI analysis. Without one, the backend will return a friendly "not configured" error unless the development fallback is enabled.

### Root-level setup

Clone the repository and work from the project root.

```bash
git clone <repository-url>
cd briefready
```

Install each part separately. The frontend and backend are independent projects with their own dependencies.

---

## Backend setup

```bash
cd backend

python -m venv .venv
source .venv/bin/activate
# On Windows:
# .venv\Scripts\activate

pip install -r requirements.txt
```

Copy the environment example and fill in real values:

```bash
cp .env.example .env
```

Then edit `backend/.env`. The important values are:

- `AI_PROVIDER`
- `AI_API_KEY`
- `AI_MODEL` (optional)
- `AI_BASE_URL` (optional, required for `AI_PROVIDER=custom`)
- `AI_TIMEOUT_SECONDS`
- `AI_MAX_OUTPUT_TOKENS`
- `AI_ALLOW_DEV_FALLBACK`
- `CORS_ORIGINS`
- `MIN_REQUEST_CHARS`
- `MAX_REQUEST_CHARS`

Run the backend with Uvicorn:

```bash
uvicorn app.main:app --reload
```

The API is available at `http://localhost:8000`. The interactive API docs are at `http://localhost:8000/docs`.

The backend `.env.example` already exists at `backend/.env.example`.

---

## Frontend setup

```bash
cd frontend

npm install
```

Copy the environment example if needed:

```bash
cp .env.example .env.local
```

Then edit `frontend/.env.local` and set:

- `VITE_API_BASE_URL` — no trailing slash, for example `http://localhost:8000` for local development.

Run the frontend in development mode:

```bash
npm run dev
```

Build the production bundle:

```bash
npm run build
```

Preview the production build locally:

```bash
npm run preview
```

The frontend `.env.example` already exists at `frontend/.env.example`.

---

## Environment variable configuration

### Backend environment variables

`AI_PROVIDER` — `openai`, `groq`, `openrouter`, `gemini`, `ollama`, or `custom`.

`AI_API_KEY` — the API key for the chosen provider. Not needed for `ollama`. Keep this on the backend only.

`AI_MODEL` — optional model override. If empty, the backend uses the provider default.

`AI_BASE_URL` — optional base URL override. Required for `AI_PROVIDER=custom` when using any OpenAI-compatible endpoint.

`AI_TIMEOUT_SECONDS` — request timeout in seconds.

`AI_MAX_OUTPUT_TOKENS` — maximum output tokens for the AI call.

`AI_ALLOW_DEV_FALLBACK` — when `true` and no AI provider is configured, the backend uses a clearly labelled rule-based development fallback. It is not AI analysis. Leave `false` in production.

`CORS_ORIGINS` — comma-separated list of allowed frontend origins for CORS. Use `*` to allow any origin, but note that credentials are then disabled.

`MIN_REQUEST_CHARS` — minimum request length in characters.

`MAX_REQUEST_CHARS` — maximum request length in characters.

`APP_NAME`, `APP_ENV`, `APP_VERSION` — runtime metadata.

### Frontend environment variables

`VITE_API_BASE_URL` — base URL of the backend API, without a trailing slash. For local development, use `http://localhost:8000`. For production, use the deployed backend URL.

---

## AI provider setup

Choose one provider for live AI analysis:

- `openai` — OpenAI chat completions
- `groq` — Groq OpenAI-compatible chat completions
- `openrouter` — OpenRouter OpenAI-compatible chat completions
- `gemini` — Google Gemini generateContent API
- `ollama` — local Ollama endpoint, no API key needed
- `custom` — any OpenAI-compatible endpoint via `AI_BASE_URL`

Set the correct `AI_PROVIDER` and `AI_API_KEY` on the backend. Do not put the API key anywhere in the frontend code or the repository. Never commit a real `.env` file.

If you do not have a key during local development, you can enable `AI_ALLOW_DEV_FALLBACK=true`. The backend will then return a clearly labelled rule-based analysis with `is_ai_generated=false` and a "Development fallback — not AI analysis" notice. This is only for development. The real AI integration stays ready for configuration.

### Provider defaults used when no model override is set

- `openai`: `gpt-4o-mini`
- `groq`: `llama-3.3-70b-versatile`
- `openrouter`: `openai/gpt-4o-mini`
- `gemini`: `gemini-2.0-flash`
- `ollama`: `llama3.1`
- `custom`: `gpt-4o-mini`

---

## Local development commands

### Backend

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm run dev
```

### Run backend tests

```bash
cd backend
pytest
```

Run with verbose output:

```bash
pytest -v
```

---

## API endpoint documentation

All endpoints are prefixed with `/api`.

### `GET /api/health`

Reports backend availability and provider configuration. It never returns secrets.

Returns:

- `status`
- `service`
- `version`
- `environment`
- `ai_provider`
- `ai_model`
- `ai_configured`
- `dev_fallback_enabled`
- `server_time`
- `endpoints`

Example response:

```json
{
  "status": "ok",
  "service": "BriefReady API",
  "version": "1.0.0",
  "environment": "development",
  "ai_provider": "openai",
  "ai_model": "gpt-4o-mini",
  "ai_configured": true,
  "dev_fallback_enabled": false,
  "server_time": "2026-12-20T10:00:00Z",
  "endpoints": [
    "GET /api/health",
    "POST /api/analyze",
    "POST /api/generate-brief",
    "POST /api/generate-questions"
  ]
}
```

### `POST /api/analyze`

Analyses the original client request and returns a validated structured analysis.

Request body:

```json
{
  "request_text": "Paste the client's message here."
}
```

Response shape: `AnalysisResponse`.

Key fields:

- `project_title`
- `project_overview`
- `project_objective`
- `confirmed`
- `unclear`
- `missing`
- `vague_phrases`
- `potential_contradictions`
- `dependencies`
- `deliverables`
- `timeline`
- `responsibilities`
- `assumptions`
- `acceptance_criteria`
- `checklist`
- `client_questions`
- `summary`
- `meta`

`summary` contains live counters:

- `total_confirmed`
- `total_unclear`
- `total_missing`
- `total_questions`
- `total_vague_phrases`
- `total_contradictions`
- `total_dependencies`
- `total_checklist_items`
- `needs_clarification`

`meta` contains:

- `provider`
- `model`
- `engine`
- `is_ai_generated`
- `fallback_notice`
- `analysed_at`
- `evidence_quotes_verified`
- `evidence_quotes_rejected`
- `warnings`

Error response shape:

```json
{
  "detail": {
    "code": "api_error_code",
    "message": "Human-friendly message."
  }
}
```

Input validation errors return `422` with a `validation_error` or `invalid_input` code. AI provider failures return `502`, `503`, `429`, `504` and similar, with codes such as `ai_not_configured`, `ai_auth_error`, `ai_rate_limited`, `ai_timeout`, `ai_unavailable` and `ai_invalid_response`.

### `POST /api/generate-brief`

Generates or refines a structured project brief from validated analysis data.

Request body:

```json
{
  "analysis": { "<AnalysisData>" },
  "instructions": "Optional refinement instruction.",
  "current_brief": { "<BriefDraft>" }
}
```

When `current_brief` is sent without instructions, the backend preserves the user's edits.

Response shape: `BriefResponse`.

Key fields:

- `project_title`
- `project_overview`
- `project_objective`
- `confirmed_scope`
- `unresolved_requirements`
- `missing_information`
- `deliverables`
- `timeline`
- `client_responsibilities`
- `assumptions_and_dependencies`
- `definition_of_done`
- `checklist`
- `definition_of_done_note`
- `meta`

The `definition_of_done_note` is:

> Suggested acceptance criteria — client approval required.

### `POST /api/generate-questions`

Generates or refines prioritised client clarification questions.

Request body:

```json
{
  "analysis": { "<AnalysisData>" },
  "instructions": "Optional refinement instruction.",
  "current_questions": [ "<ClientQuestion>" ]
}
```

When `current_questions` is sent without instructions, the backend preserves the current questions.

Response shape: `QuestionsResponse`.

Key fields:

- `high`
- `medium`
- `low`
- `total`
- `meta`

Each question contains:

- `question`
- `reason`
- `priority`
- `related_requirement`
- `related_finding_id`

---

## Testing instructions

BriefReady should be tested against the following scenarios.

### Test 1 — Vague request

Input:

> I want a modern website for my business. Make it attractive and fast. I need it ASAP.

Expected:

- The website request should be identified.
- "Modern" and "attractive" should be flagged as unclear.
- "Fast" should be flagged as an undefined performance requirement.
- "ASAP" should be flagged as an undefined deadline.
- Relevant missing information should be identified.

### Test 2 — Detailed request

Input:

> Build a three-page portfolio website with Home, About and Contact pages. Use React. The deadline is January 15, 2027. The client will provide the logo and content.

Expected:

- Three pages should be extracted.
- React should be extracted.
- The exact deadline should be extracted.
- The client-provided logo and content should be extracted.
- Additional requirements should not be invented.

### Test 3 — Potential contradiction

Input:

> Build a free subscription platform where users pay ₹199 every month.

Expected:

- A potential pricing ambiguity should be flagged.
- A clarification question should be generated.

### Test 4 — Missing information

Input:

> Create an online shopping website with payment functionality.

Expected:

- E-commerce functionality should be identified.
- Payment functionality should be identified.
- Payment provider should be flagged as missing.
- Other relevant missing details should be identified.

### Test 5 — Optional feature

Input:

> Build a portfolio website. Maybe add a blog if possible.

Expected:

- Portfolio should be confirmed.
- Blog should be optional or unclear.
- Blog should not be presented as mandatory.

### Test 6 — Very short input

Input:

> Need an app.

Expected:

- An app should be identified.
- Major missing information should be identified.
- Useful questions should be generated.
- Functionality should not be invented.

### Test 7 — Empty input

Expected:

- A validation error.
- No AI API call.

### Test 8 — AI provider failure

Expected:

- A friendly error message.
- The original request preserved.
- A retry option.

Backend tests live in `backend/tests/`. Run them with `pytest` from the `backend` directory.

---

## Deployment instructions

The production frontend talks to the production backend through `VITE_API_BASE_URL`. The backend must be deployed first or at the same time, and its URL must be set in the frontend environment.

### Backend deployment on Render

Use the provided `render.yaml` at the repository root. The backend should run with Gunicorn or Uvicorn in production, expose the health endpoint, and have its environment variables configured through the Render dashboard or the Blueprint file.

The backend `.env.example` lists the required variables. Do not commit a real `.env`.

CORS must allow the deployed frontend origin. Set `CORS_ORIGINS` to the live frontend URL or use `*` if credentials are not needed.

The backend health endpoint is `GET /api/health`.

### Frontend deployment on Vercel

Use the provided `vercel.json` at the repository root. The frontend is a static Vite build. Set `VITE_API_BASE_URL` in the Vercel environment variables to the live backend URL.

Do not leave localhost API references in the production build. The frontend API client reads `VITE_API_BASE_URL` at build and runtime and defaults to `http://localhost:8000` only when nothing is configured.

### CORS and API base URL

- Backend CORS must list the deployed frontend origin(s).
- Frontend `VITE_API_BASE_URL` must point to the deployed backend.
- Neither side should contain real API keys.

### Deployment checklist

- Backend health endpoint responds publicly.
- Frontend build completes without errors.
- Frontend environment points to the live backend URL.
- Backend environment has a valid AI provider key or an explicit decision to use the development fallback.
- CORS allows the live frontend origin.
- No real credentials are committed.

---

## Known limitations

- No user accounts, login or persistent server-side storage. Edits are kept in browser storage for the active session only.
- Without a configured AI provider, live AI analysis is not available unless the development fallback is enabled. The fallback is a labelled rule-based engine, not AI analysis.
- The default provider defaults and token/timeout settings are sensible starting points, but each provider may need provider-specific tuning.
- Some AI responses may still need human review, especially around evidence quotes and classification.
- The current UI and services are built for the core workflow. Advanced features such as team collaboration, project history and account management are out of scope for this release.

---

## Future improvements

- Real-time AI provider health and richer provider-specific error guidance.
- More robust evidence-quote validation and contradiction detection tuning.
- Additional provider support and per-provider model defaults.
- Better handling of long or multi-message client histories.
- Export formats beyond Markdown and plain text.
- Optional server-side brief storage with user accounts.
- Improved mobile and accessibility hardening.
- More comprehensive automated tests for the full integration path.

---

## Responsible AI and privacy considerations

- API keys stay on the backend only. They are never exposed in frontend code or the repository.
- Client requests are not stored unnecessarily. The backend does not log complete client messages in production.
- AI-generated content is labelled as such, and the interface encourages human review before sharing.
- Evidence quotes are validated against the original request. Missing information explicitly states that no supporting information was provided.
- Assumptions, suggestions and "to be confirmed" items are clearly labelled and separated from confirmed requirements.
- Never paste confidential client information unless you have permission to process it.

Privacy notice shown in the interface:

> Review AI-generated findings before sharing. Do not include confidential information unless you have permission to process it.

Full privacy notice:

> Your project request is analysed to generate a structured brief. Review the findings before sharing, and avoid including confidential information unless you have permission to process it.

AI content notice:

> AI-generated content can contain mistakes. Review all findings, labels and quotes before sharing with anyone.

---

## UI strings implemented in the frontend

The following exact strings from the specification are already implemented in the frontend:

- Main heading: **Turn vague project requests into clear project briefs.**
- Supporting text: **Paste a client's message. BriefReady identifies confirmed requirements, unclear expectations and missing information before you begin.**
- Input placeholder: **Paste your client's project request here...**
- Privacy notice shown near the input: **Review AI-generated findings before sharing. Do not include confidential information unless you have permission to process it.**
- Definition-of-done note: **Suggested acceptance criteria — client approval required.**
- Timeline fallback text: **Exact project deadline: To be confirmed.**
- Sample request: **Hey! I need a modern website for my clothing brand. Something clean and attractive, preferably similar to some popular fashion websites. It should have product pages, payment options and maybe a blog. I need it ASAP because we're launching soon. Make sure it works well on mobile too. Let me know the cost.**
- API error body shape used by the frontend and backend: `{"detail":{"code":...,"message":...}}`

---

## Deliverables checklist for this release

- Complete frontend source code
- Complete backend source code
- Real AI API integration architecture, provider-independent and configurable through environment variables
- Structured AI analysis with confirmed/unclear/missing classification
- Evidence-backed findings
- Vague language detection
- Potential contradiction detection
- Dependency identification
- Project brief generator
- Editable deliverables checklist
- Prioritised client questions
- Copy functionality
- Download functionality
- Responsive interface
- Error handling
- Backend tests
- README documentation
- Environment example files
- Deployment instructions
- Public repository preparation
- Known limitations
- Features completed
- Remaining improvements

---

## License

This project was created for CodeUnited India 2026 — Round 2 by team VMAX.
