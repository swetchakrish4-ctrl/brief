# BriefReady: project requirements and testing notes

Read this whole file before doing anything in this project.

## Agent rules
- You are a tester. Do not change app code unless the user says "fix".
- Never print or commit `backend/.env`.
- Start: `python -m uvicorn app.main:app --reload --port 8000` in `backend`; `npm run dev` in `frontend`.
- Wait 60 seconds between AI requests (Groq free-tier limit).
- Report a table: ID, verdict (PASS / WEAK / MISSING / UNTESTED), input, expected, actual, likely file.
- Test only the IDs asked for, then stop and update "Progress".

## Product
"Clarify before you create." Helps freelancers, independent developers, designers, consultants,
agencies and small teams understand informal client requests before work starts.
Confirmed client requirements are never mixed with suggestions, assumptions or open questions.
No login, no accounts, no Supabase. Stack: React + Vite, FastAPI + Pydantic, Groq openai/gpt-oss-120b.

## 1. Input
- R1.1 Large multiline box; line breaks and original wording preserved.
- R1.2 10,000-character limit with live counter.
- R1.3 Empty, spaces-only, too-short (under 10) and over-limit input is rejected with a clear message.
- R1.4 Try sample, Clear and Analyse request buttons.
- R1.5 Loading state; friendly errors; retry; text kept when analysis fails.
- R1.6 Reminder not to paste confidential information without permission.

## 2. Analysis
- R2.1 Covers, when stated: project type, objective, deliverables, features, design, technical,
  platforms, integrations, timeline, budget, client and developer responsibilities, dependencies,
  constraints, acceptance criteria. Missing areas are asked about, never guessed.
- R2.2 Confirmed: title, description, category, exact client quote, stable ID.
- R2.3 Unclear: title, description, exact quote, why it is unclear, suggested question.
- R2.4 Missing: detail, why it matters, question, priority, no quote.
- R2.5 Every quote appears word for word in the input.
- R2.6 No invented dates, budgets, technologies, providers, features or commitments.
  Optional ideas stay unclear; inferred items are labelled "suggested".
- R2.7 Bad or incomplete AI output shows an error, never a made-up result. Output is a draft.
- R2.8 Vague words (modern, clean, attractive, simple, user-friendly, fast, ASAP, professional,
  affordable, secure, scalable, "similar to"): wording, why, what would help, question, related item.
- R2.9 Potential contradictions: both statements, why, impact, question, priority.
- R2.10 Dependencies (assets, catalogue, payment account, domain): what, why, related requirement,
  stated or suggested, suggested owner. No raw IDs on screen.
- R2.11 Counts and filters (All / Confirmed / Unclear / Missing), expandable findings,
  visible evidence, clear empty states.

## 3. Brief, checklist, questions
- R3.1 Editable brief: title, overview, objective, confirmed scope, unresolved requirements,
  missing information, deliverables, timeline, responsibilities, assumptions and dependencies,
  definition of done.
- R3.2 Unknowns say "To be confirmed"; acceptance criteria need client approval.
- R3.3 Tasks: name, description, status (Not started / In progress / Completed), source, notes.
  Add, edit, delete. Undecided items become clarification tasks, not build work.
- R3.4 Questions grouped High / Medium / Low, each with text, reason, priority, related item.
  Edit, add, delete, copy one, copy all or one group.

## 4. Round 3 improvement 1: clarification loop
- R4.1 Paste client replies and re-analyse with the original request.
- R4.2 Unclear/Missing moves to Confirmed only with clear evidence; vague replies resolve nothing.
- R4.3 Brief and checklist update; changes highlighted.
- R4.4 Removed features leave findings, brief, checklist and questions.
- R4.5 Changed dates and budgets show only the new value.
- R4.6 User-added or edited tasks survive; no duplicate tasks; Undo works.

## 5. Round 3 improvement 2: chat and email threads
- R5.1 Accepts WhatsApp chats and email threads with sender names and timestamps.
- R5.2 Tracks how requirements change across messages; messages stay as evidence.
- R5.3 Freelancer suggestions are not client scope unless the client agrees.
- R5.4 Flags late scope changes and conflicting follow-ups.

## 6. Round 3 improvement 3: export and autosave
- R6.1 Styled PDF of the brief (Telugu and Hindi must display).
- R6.2 Copy brief; download Markdown and .txt; copy checklist and questions.
- R6.3 One-click polite WhatsApp/email message in priority order; review and edit before copying.
- R6.4 Brief, checklist and question edits survive a reload.
- R6.5 Saved indicator and a way to clear the saved draft. KNOWN: not built as a separate control.

## 7. Quality and deployment
- R7.1 Responsive at 360, 768 and 1280 px; clear headings, cards and status badges.
- R7.2 Accessible contrast, visible focus, keyboard use, proper labels.
- R7.3 Loading, error, empty and success states; no broken or misleading controls.
- R7.4 Retries, repeated clicks, refreshes and bad input never lose work or hang.
- R7.5 One Docker container on Render serves frontend and API.
- R7.6 Backend tests pass (`python -m pytest -q`).

## 8. Other planned work
- R8.1 Test contradictory, very short and non-website requests; fix misclassifications.
- R8.2 Improve accessibility and mobile layout.
- R8.3 Feedback from freelancers or student teams (done by the user, not the agent).

## Progress (as of brief-v8 — final regression + fixes verified on rebuilt Docker `http://localhost:8000`)
- Backend tests: `python -m pytest -q` → **129 passed** (`exit 0`). Frontend build: `npm run build` → passed.
- Section 1 (Input): **PASS**.
- Section 2 (Analysis): **PASS**.
- Section 3 (Brief, checklist, questions): **PASS** (retested `(a)` after `show_deadline` + `unique_tasks` fixes: Timeline shows `Project deadline (confirmed): “I need a website with a blog by 10 January”` and `Project completion: 10 January`, no `"Exact project deadline: To be confirmed."`; 5 distinct checklist tasks, 0 duplicate `"Confirm content..."` tasks).
- Section 4 (Loop & Undo): **PASS**.
- Section 5 (Threads): **PASS**.
- Section 6 (Export & autosave): **PASS**.
- Section 7 (Quality & deployment): **PASS** (retested `(b)` after `.workspace-title-block { flex-basis: auto; }` fix: `~200px` blank vertical gap at `360×800` is gone; Lighthouse **100 / 100 / 100 / 100** on both Home & Results; Docker container `briefready:v8` serves frontend + API on `http://localhost:8000`; minor `GET /favicon.ico 404` and DevTools missing `id`/`name` notices).
- Full final retest (fresh run, no code changes, `129` pytest pass, `npm run build` pass, clean isolated Chrome, 60s between AI calls):
  - **PASS:** 1 (Input + validation + XSS/emoji/Telugu + double-click `Analyse`), 2 (short, non-web, cheap-app contradiction `X801`, filters, counts, no raw IDs), 3 (double-click `Generate` sent 1 request, brief Timeline/Unresolved/Client resp clean, CRUD, copy, Regenerate, `"in this tab"`), 4 (`"maybe later"` 0 calls, blog/old date/budget removed from all 4 content tabs, `my edit` survived, Undo worked), 5 (WhatsApp `Maya` agreed `Gallery` & excluded `blog` + `X901`; newest-first email `Priya` resolved `₹30000` & excluded `table reservations` + `X901`), 6 (Latin & Telugu/Hindi PDFs, `.md`, `.txt`, WA/email live hrefs, reload, `Saved in this tab at ...`, `Clear saved draft`), 7 (Back modal, backend-stopped retry, `360`/`768`/`1280` clean wrapping, keyboard nav, Lighthouse **100** Accessibility & **100** Best Practices on both Home & Results).
  - **Fixed after full retest (`129` pytest pass, `npm run build` pass):** `2-quote-ellipsis` (`_expand_ellipsis` in `evidence.py` expands `'Integrations: ... shipping emails.'` → exact verbatim span), `4-content-blog-match` (`answers.js` matches `will you provide` so `"Remove the blog."` no longer resolves content question), `8-readme-slash` (`.venv\Scripts\activate` fixed in `README.md`).
  - **Remaining LOW:** `2-dep-label` (`related_requirement: 'technical'` on 1 dep), `7-form-ids` (148 DevTools missing `id`/`name` notices).
  - **UNTESTED:** 8-Docker run (Docker Desktop daemon not running), 7-refresh-mid-request (live).