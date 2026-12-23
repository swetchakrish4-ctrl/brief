# MASTER BUILD PROMPT: BRIEFREADY
## CodeUnited India 2026 — Round 2
### Team: VMAX

You are an expert full-stack software engineer, AI/ML engineer, product architect, UI/UX designer and software quality engineer.

Your task is to design and build a complete, functional, professional-grade web application called **BriefReady**.

You must approach this as a real software product intended for a competitive hackathon. Do not build a basic demonstration, static mockup, generic chatbot or frontend-only prototype.

You are responsible for producing a working application with a functional frontend, backend, AI integration, structured analysis engine, editable outputs, error handling, testing and deployment-ready configuration.

Read the entire specification before beginning implementation.

---

# PART 1 — PRODUCT IDENTITY

## 1.1 Product name

BriefReady

## 1.2 Tagline

"Clarify before you create."

## 1.3 Product category

AI-powered project requirement analysis and clarification platform.

## 1.4 Product vision

BriefReady helps freelancers, independent developers, small development teams and agencies understand exactly what their clients expect before starting a project.

Clients frequently communicate project requirements through vague emails, WhatsApp messages, chat conversations and informal descriptions.

These messages often contain:
- Unclear expectations.
- Vague descriptions.
- Missing project information.
- Undefined deadlines.
- Ambiguous deliverables.
- Unspecified technical requirements.
- Conflicting statements.
- Unclear responsibilities.

BriefReady analyses these messages and transforms them into structured, evidence-backed and editable project briefs.

## 1.5 Core value proposition

BriefReady does not merely summarise client messages.

It distinguishes between:

1. What the client explicitly requested.
2. What the client mentioned but did not adequately explain.
3. What information is missing.
4. What decisions must be clarified before development.
5. What deliverables can reasonably be derived from confirmed requirements.

It then generates:
- A structured project brief.
- A deliverables checklist.
- Prioritised client clarification questions.
- Suggested acceptance criteria.
- A clear list of assumptions and dependencies.

The application must never invent client requirements or present assumptions as confirmed facts.

---

# PART 2 — TARGET USERS

Design the application for:

1. Freelancers.
2. Independent software developers.
3. Small software development teams.
4. Web development agencies.
5. UI/UX designers.
6. Project managers.
7. Consultants.
8. Small businesses working with external developers.

The application must be simple enough for a non-technical freelancer to use.

No technical knowledge should be required to understand the results.

---

# PART 3 — CORE USER WORKFLOW

The complete application must support this workflow:

STEP 1: User opens BriefReady.

STEP 2: User pastes an original client request.

STEP 3: User clicks Analyse Request.

STEP 4: Backend validates the input.

STEP 5: AI analyses the request.

STEP 6: The system extracts project requirements.

STEP 7: Requirements are classified into:
- Confirmed.
- Unclear.
- Missing.

STEP 8: The system identifies vague language, potential contradictions and dependencies.

STEP 9: The system displays evidence from the original request.

STEP 10: User reviews the analysis.

STEP 11: User generates a structured project brief.

STEP 12: User edits the generated brief.

STEP 13: User reviews and modifies the deliverables checklist.

STEP 14: User reviews and modifies prioritised client questions.

STEP 15: User copies or downloads the final results.

The entire workflow must work without requiring user registration or sign-in.

---

# PART 4 — TECHNOLOGY STACK

Use the following architecture unless a genuine technical limitation requires a documented alternative.

## Frontend

- React.
- Vite.
- JavaScript or TypeScript.
- HTML5.
- CSS3.
- Lucide React icons.

## Backend

- Python.
- FastAPI.
- Pydantic.
- Uvicorn.

## AI

Use an actual Large Language Model API.

The architecture should be provider-independent where practical.

The AI provider must be configurable through environment variables.

Do not hardcode API keys.

Do not expose API keys in frontend code.

Do not simulate AI functionality with hardcoded responses.

## Data exchange

- JSON.
- Structured API responses.
- Pydantic validation.

## Deployment

Prepare the application for:

- Frontend: Vercel or equivalent.
- Backend: Render or equivalent.

## Version control

- Git.
- GitHub.

---

# PART 5 — FRONTEND DESIGN AND USER EXPERIENCE

The interface must look like a polished, modern SaaS product.

Do not make it look like a generic AI chatbot.

Avoid unnecessary dashboards, complicated navigation and decorative elements that interfere with the main workflow.

## 5.1 Design direction

Use a professional, minimal and premium visual style.

Design characteristics:

- Clean typography.
- Generous spacing.
- Consistent alignment.
- Carefully designed cards.
- Subtle borders.
- Rounded corners.
- Restrained shadows.
- Clear visual hierarchy.
- Consistent icons.
- Responsive layouts.
- Accessible colour contrast.

Use a consistent design system.

Define reusable:
- Colours.
- Typography.
- Spacing.
- Border radii.
- Buttons.
- Cards.
- Form controls.
- Status indicators.
- Badges.
- Modal components.

Do not use excessive gradients, animations or unnecessary visual effects.

## 5.2 Branding

Product name: BriefReady.

Tagline: Clarify before you create.

Create a simple, professional text-based logo or icon.

The branding should communicate:
- Clarity.
- Structure.
- Trust.
- Professionalism.
- Productivity.

---

# PART 6 — SCREEN 1: LANDING AND REQUEST INPUT

This is the main entry point.

The screen must immediately communicate what BriefReady does.

## Required elements

### Header

Include:
- BriefReady logo.
- Product name.
- Small navigation or informational links if useful.

Do not add unnecessary account-related navigation.

### Main heading

"Turn vague project requests into clear project briefs."

### Supporting description

"Paste a client's message. BriefReady identifies confirmed requirements, unclear expectations and missing information before you begin."

### Request input area

Provide a large multiline text area.

Placeholder:

"Paste your client's project request here..."

Requirements:

- Minimum input validation.
- Maximum input length of 10,000 characters.
- Character counter.
- Preserve line breaks.
- Preserve the original wording.
- Clear button.
- Sample request button.
- Analyse Request button.

### Sample request

Include the following realistic sample:

"Hey! I need a modern website for my clothing brand. Something clean and attractive, preferably similar to some popular fashion websites. It should have product pages, payment options and maybe a blog. I need it ASAP because we're launching soon. Make sure it works well on mobile too. Let me know the cost."

The Try Sample button must populate the text area automatically.

### Input validation

Handle:

- Empty input.
- Whitespace-only input.
- Extremely short requests.
- Requests exceeding the maximum length.
- Special characters.
- Multiple paragraphs.
- Network errors.

Do not send invalid requests to the AI provider.

### Privacy notice

Display:

"Review AI-generated findings before sharing. Do not include confidential information unless you have permission to process it."

---

# PART 7 — SCREEN 2: AI ANALYSIS ENGINE

This is the most important technical component.

Build a genuine AI-powered requirement analysis engine.

It must understand the client's message and return structured information.

Do not simply ask an LLM to summarise the input.

## 7.1 Information extraction

Extract the following categories whenever supported by the original request:

1. Project type.
2. Project objective.
3. Deliverables.
4. Functional features.
5. Design requirements.
6. Technical requirements.
7. Platforms.
8. Integrations.
9. Timeline.
10. Budget.
11. Client responsibilities.
12. Developer responsibilities.
13. Dependencies.
14. Constraints.
15. Acceptance criteria, if explicitly provided.

Do not assume every category must contain information.

If something is not provided, classify it appropriately.

## 7.2 Requirement classification

Every extracted requirement must be classified into one of three primary categories.

### A. CONFIRMED

Definition:

Information explicitly stated by the client.

Example:

Client message:

"I need a website with a product catalogue."

Finding:

Title: Product catalogue.

Description: The client explicitly requested a product catalogue.

Evidence: "with a product catalogue"

Classification: Confirmed.

### B. UNCLEAR

Definition:

Information mentioned by the client but not specific enough to become an actionable requirement.

Example:

Client message:

"Make the website modern and attractive."

Finding:

Title: Visual design expectations.

Description: The client expressed a design preference but did not define a visual direction.

Evidence: "modern and attractive"

Suggested clarification:

"Could you share two or three websites whose design you like?"

Classification: Unclear.

### C. MISSING

Definition:

Relevant information not supplied in the original message.

Example:

Client requests an e-commerce website but does not specify a payment gateway.

Finding:

Title: Payment provider.

Reason: The client requested payment functionality but did not specify the provider.

Suggested question:

"Which payment methods or payment provider would you like to support?"

Classification: Missing.

IMPORTANT:

Do not fabricate source quotations for missing information.

Missing findings must explain that the relevant detail was not supplied.

## 7.3 Conservative classification rules

These rules are mandatory.

- Never classify an assumption as confirmed.
- Never invent a deadline.
- Never invent a budget.
- Never invent technologies.
- Never invent client decisions.
- Never invent features.
- Never assume a payment provider.
- Never assume a design preference.
- Never convert an optional feature into a mandatory feature.
- Distinguish explicitly stated requirements from suggested recommendations.

For example:

"Maybe add a blog if possible."

The blog must be classified as optional or unclear, not confirmed.

"ASAP."

The exact deadline must be classified as missing or unresolved.

---

# PART 8 — SCREEN 3: ANALYSIS RESULTS

Create a professional analysis results interface.

## 8.1 Analysis overview

Display dynamically calculated counters:

- Total confirmed requirements.
- Total unclear requirements.
- Total missing information.
- Total generated questions.

Do not hardcode these values.

## 8.2 Confirmed section

Each confirmed finding must contain:

- Requirement title.
- Description.
- Category.
- Exact source quotation.
- Optional confidence or evidence status.

## 8.3 Unclear section

Each unclear finding must contain:

- Requirement title.
- Description.
- Reason for ambiguity.
- Exact source quotation.
- Suggested clarification.

## 8.4 Missing section

Each missing finding must contain:

- Missing information title.
- Explanation.
- Why it matters.
- Suggested question.
- Priority.

## 8.5 Filtering

Provide filters:

- All.
- Confirmed.
- Unclear.
- Missing.

## 8.6 Expandable findings

Users should be able to expand or select individual findings to inspect details.

## 8.7 Evidence traceability

This is a core product differentiator.

Every confirmed and unclear finding must show the exact original wording supporting it.

The user should be able to verify the AI's interpretation.

For missing information, explicitly indicate that no supporting information was provided.

If a quotation does not exist in the original request, do not fabricate one.

---

# PART 9 — VAGUE LANGUAGE DETECTION

Build a dedicated ambiguity detection capability.

Detect phrases such as:

- Modern.
- Attractive.
- Clean.
- Simple.
- User-friendly.
- Fast.
- ASAP.
- Professional.
- Advanced.
- Affordable.
- Fully functional.
- Secure.
- Scalable.
- High quality.
- Similar to popular websites.

For every detected phrase, return:

1. Original phrase.
2. Explanation of why it is vague.
3. What needs clarification.
4. Suggested client question.
5. Related requirement.

Use a hybrid approach:

- Rule-based detection for common phrases.
- AI contextual analysis for more complex or uncommon ambiguity.

Do not rely exclusively on a fixed dictionary.

For example:

"Make it look like something a premium brand would launch."

This should also be recognised as an unclear design expectation.

---

# PART 10 — CONTRADICTION DETECTION

Build a capability to identify potentially conflicting requirements.

Example:

"Build a completely free website with paid premium subscriptions."

Expected result:

Potential contradiction or ambiguity.

Explanation:

The client describes the platform as free while also mentioning paid subscriptions. The intended pricing model is unclear.

Suggested question:

"Should the platform offer free access, paid subscriptions, or a combination of both?"

Important:

Do not automatically label every unusual combination as a contradiction.

Consider context and use the label "Potential contradiction" when appropriate.

Each finding should contain:

- Relevant statements.
- Explanation.
- Impact.
- Suggested clarification.
- Priority.

---

# PART 11 — DEPENDENCY DETECTION

Identify important project prerequisites.

Example:

A client requests an e-commerce website.

Potential dependencies:

- Product images.
- Product descriptions.
- Brand logo.
- Product catalogue.
- Payment provider account.
- Domain and hosting access.

Each dependency should include:

- Dependency name.
- Why it is needed.
- Related requirement.
- Suggested responsible party, if reasonably inferable.
- Whether it was explicitly stated or suggested.

Never claim that the client agreed to provide something unless the original message explicitly says so.

---

# PART 12 — SCREEN 4: PROJECT BRIEF GENERATOR

Generate a professional, structured project brief.

This is one of the application's main outputs.

The brief must contain the following sections.

## 12.1 Project Overview

A concise description of the project.

Use only information supported by the request.

## 12.2 Project Objective

Describe what the client wants to achieve.

If the objective is uncertain, mark it as requiring confirmation.

## 12.3 Confirmed Scope

List explicitly requested requirements.

Do not include assumptions.

## 12.4 Unresolved Requirements

List requirements that were mentioned but remain unclear.

## 12.5 Missing Information

List relevant details that were not provided.

## 12.6 Deliverables

List deliverables derived from confirmed requirements.

Unresolved deliverables must be marked:

"To be confirmed."

## 12.7 Timeline

Include explicitly stated deadlines and milestones.

If the client says ASAP, display:

"Exact project deadline: To be confirmed."

## 12.8 Client Responsibilities

Identify materials or decisions the client may need to provide.

Clearly distinguish confirmed responsibilities from suggested responsibilities.

## 12.9 Assumptions and Dependencies

List unresolved decisions and prerequisites.

Clearly label suggestions.

## 12.10 Definition of Done

Generate suggested acceptance criteria.

Example:

- Required website pages are implemented.
- Product catalogue works.
- Agreed payment functionality is tested.
- Website works at agreed mobile screen sizes.
- Client approves final deliverables.

Label these:

"Suggested acceptance criteria — client approval required."

Never present suggested acceptance criteria as client-approved requirements.

---

# PART 13 — SCREEN 5: DELIVERABLES CHECKLIST

Generate an actionable checklist from the brief.

Example:

- Create website structure.
- Implement product catalogue.
- Implement agreed payment functionality.
- Build responsive layouts.
- Test website on mobile.
- Review final website with client.

Each checklist item must contain:

- Task name.
- Description.
- Status.
- Source classification.
- Optional notes.

Status options:

1. Not started.
2. In progress.
3. Completed.

Users must be able to:

- Add tasks.
- Edit tasks.
- Delete tasks.
- Mark tasks complete.
- Mark tasks incomplete.
- Update task status.

Do not automatically turn unconfirmed decisions into implementation tasks.

For example:

If the payment provider is unknown, create:

"Confirm payment provider."

Do not create:

"Integrate Razorpay."

---

# PART 14 — SCREEN 6: CLIENT QUESTIONS GENERATOR

Generate useful clarification questions.

Group questions by priority.

## High priority

Questions required to define the scope or begin essential work.

Examples:

- What is the exact launch date?
- Which payment methods should the website support?
- How many products will be included initially?

## Medium priority

Questions important for planning and implementation.

Examples:

- Should the blog be included in the initial release?
- Could you share reference websites?

## Low priority

Questions that improve the final outcome but are not immediately blocking.

Examples:

- Do you have a preferred font?
- Is there a preferred colour palette?

Each question must include:

- Question text.
- Reason for asking.
- Priority.
- Related requirement.

Users must be able to:

- Edit questions.
- Delete questions.
- Add questions.
- Copy individual questions.
- Copy all questions.
- Copy questions grouped by priority.

Questions should sound natural and professional.

Avoid robotic, repetitive or unnecessarily long questions.

---

# PART 15 — SCREEN 7: EDITABLE OUTPUTS

All generated outputs must remain editable.

The user must be able to edit:

- Project title.
- Project overview.
- Objective.
- Confirmed requirements.
- Unclear requirements.
- Missing information.
- Deliverables.
- Timeline.
- Responsibilities.
- Assumptions.
- Acceptance criteria.
- Checklist tasks.
- Client questions.

Editing must be reliable.

Do not unexpectedly overwrite user modifications.

For Round 2, persistent user accounts and database storage are not required.

Use browser state or another simple approach to preserve edits during the active session.

Provide:

1. Copy project brief.
2. Copy client questions.
3. Copy checklist.
4. Download project brief.
5. Download as Markdown or text.

Ensure copied content is properly formatted.

---

# PART 16 — AI SYSTEM PROMPT

Design a detailed system prompt for the LLM.

The AI must behave as a professional project requirements analyst.

It must:

1. Analyse the original client request.
2. Extract explicitly stated requirements.
3. Separate confirmed, unclear and missing information.
4. Preserve exact source quotations.
5. Detect vague language.
6. Identify potential contradictions.
7. Identify project dependencies.
8. Generate useful clarification questions.
9. Prioritise questions.
10. Generate a structured project brief.
11. Generate a deliverables checklist.
12. Suggest acceptance criteria.
13. Mark unresolved details as "To be confirmed."
14. Distinguish client commitments from suggestions.
15. Avoid inventing information.
16. Return valid structured JSON.

The AI must not:

- Fabricate client statements.
- Invent requirements.
- Assume dates.
- Assume budgets.
- Assume technologies.
- Assume integrations.
- Invent source quotations.
- Treat optional features as mandatory.
- Present suggestions as confirmed facts.

The backend must validate the AI response before returning it to the frontend.

---

# PART 17 — BACKEND AND API DESIGN

Build a proper FastAPI backend.

Suggested endpoints:

### GET /api/health

Purpose:
Check backend availability.

Return:
- Service status.
- Basic API information.

### POST /api/analyze

Purpose:
Analyse the original client request.

Input:
- Original request text.

Processing:
1. Validate request.
2. Construct AI prompt.
3. Call AI provider.
4. Parse response.
5. Validate structured data.
6. Check evidence quotations.
7. Return structured analysis.

### POST /api/generate-brief

Purpose:
Generate or refine a structured brief using the analysis data.

### POST /api/generate-questions

Purpose:
Generate or refine clarification questions.

You may consolidate endpoints if the architecture is cleaner, but preserve clear separation of responsibilities.

## Backend requirements

- Pydantic models.
- Proper HTTP status codes.
- Input validation.
- Environment-variable configuration.
- API timeout handling.
- AI provider error handling.
- JSON parsing.
- Structured output validation.
- Useful error messages.
- No API key exposure.
- No unnecessary storage of client requests.

Use asynchronous API calls where appropriate.

---

# PART 18 — JSON DATA SCHEMA

Create a clearly defined schema.

An illustrative structure:

{
  "project_title": "Clothing Brand Website",
  "project_overview": "...",
  "project_objective": "...",
  "confirmed": [
    {
      "id": "C001",
      "title": "Product catalogue",
      "description": "...",
      "source_quote": "with product pages",
      "category": "feature"
    }
  ],
  "unclear": [
    {
      "id": "U001",
      "title": "Visual design",
      "description": "...",
      "source_quote": "modern and attractive",
      "reason": "...",
      "suggested_question": "..."
    }
  ],
  "missing": [
    {
      "id": "M001",
      "title": "Launch date",
      "reason": "...",
      "impact": "...",
      "priority": "high",
      "suggested_question": "..."
    }
  ],
  "vague_phrases": [],
  "potential_contradictions": [],
  "dependencies": [],
  "deliverables": [],
  "timeline": [],
  "responsibilities": [],
  "assumptions": [],
  "acceptance_criteria": [],
  "checklist": [],
  "client_questions": []
}

This is an illustrative structure, not a complete final schema.

You must define complete Pydantic models with appropriate validation.

Use stable IDs so that findings can be linked to questions, dependencies and checklist items.

---

# PART 19 — ERROR HANDLING AND RELIABILITY

The application must handle real-world failures.

## Input errors

- Empty input.
- Invalid input.
- Input exceeding maximum length.

## AI errors

- API key missing.
- Invalid API key.
- Provider unavailable.
- Request timeout.
- Rate limit exceeded.
- Invalid JSON.
- Unexpected response format.
- Incomplete response.

## Frontend errors

- Backend unavailable.
- Network disconnected.
- Analysis request failed.
- Copy operation failed.
- Download failed.

Display clear, user-friendly messages.

Do not expose internal stack traces or API credentials.

When an analysis fails:

- Preserve the original input.
- Provide a retry option.
- Do not display fabricated results.
- Do not silently replace the request.

---

# PART 20 — PRIVACY AND RESPONSIBLE AI

Implement the following:

1. Keep API keys on the backend.
2. Do not expose client requests publicly.
3. Avoid unnecessary storage.
4. Avoid logging complete client messages in production.
5. Validate all input.
6. Safely render AI-generated output.
7. Provide an AI-generated content notice.
8. Encourage human review before sharing.
9. Do not invent evidence.
10. Clearly label assumptions and suggestions.

Privacy notice:

"Your project request is analysed to generate a structured brief. Review the findings before sharing, and avoid including confidential information unless you have permission to process it."

---

# PART 21 — RESPONSIVE DESIGN AND ACCESSIBILITY

The website must work on:

- Desktop.
- Laptop.
- Tablet.
- Mobile.

Requirements:

- Responsive layout.
- Readable text.
- Accessible colour contrast.
- Keyboard-accessible controls.
- Visible focus states.
- Proper labels for input fields.
- Descriptive button text.
- Screen-reader-friendly structure where practical.
- No horizontal overflow.
- Touch-friendly buttons.

Do not sacrifice usability for visual effects.

---

# PART 22 — TESTING REQUIREMENTS

Create and execute tests for the following scenarios.

## Test 1 — Vague request

Input:

"I want a modern website for my business. Make it attractive and fast. I need it ASAP."

Expected:
- Identify website request.
- Flag modern and attractive as unclear.
- Flag fast as an undefined performance requirement.
- Flag ASAP as an undefined deadline.
- Identify relevant missing information.

## Test 2 — Detailed request

Input:

"Build a three-page portfolio website with Home, About and Contact pages. Use React. The deadline is January 15, 2027. The client will provide the logo and content."

Expected:
- Extract three pages.
- Extract React.
- Extract exact deadline.
- Extract client-provided logo and content.
- Avoid inventing additional requirements.

## Test 3 — Potential contradiction

Input:

"Build a free subscription platform where users pay ₹199 every month."

Expected:
- Flag potential pricing ambiguity.
- Generate a clarification question.

## Test 4 — Missing information

Input:

"Create an online shopping website with payment functionality."

Expected:
- Identify e-commerce functionality.
- Identify payment functionality.
- Flag payment provider as missing.
- Identify other relevant missing details.

## Test 5 — Optional feature

Input:

"Build a portfolio website. Maybe add a blog if possible."

Expected:
- Portfolio is confirmed.
- Blog is optional or unclear.
- Blog is not presented as mandatory.

## Test 6 — Very short input

Input:

"Need an app."

Expected:
- Identify that an app is requested.
- Identify major missing information.
- Generate useful questions.
- Do not invent functionality.

## Test 7 — Empty input

Expected:
- Validation error.
- No AI API call.

## Test 8 — AI provider failure

Expected:
- Friendly error.
- Original request preserved.
- Retry option.

Create automated tests for backend validation and core functionality wherever practical.

---

# PART 23 — WHAT NOT TO BUILD

Do not waste development time on:

- User registration.
- Login systems.
- Subscription payments.
- Admin dashboards.
- Team collaboration.
- Project management boards.
- Live chat.
- Email integrations.
- Google Drive integrations.
- Complex analytics.
- Native mobile applications.

These are not required for the initial product.

Prioritise the actual requirement-analysis workflow.

---

# PART 24 — PROJECT STRUCTURE

Create a clean and maintainable folder structure.

Suggested structure:

briefready/
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── services/
│   │   ├── utils/
│   │   ├── styles/
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   ├── services/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── prompts/
│   │   └── utils/
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
│
├── README.md
├── .gitignore
└── deployment configuration files

You may modify this structure when there is a strong architectural reason.

Keep frontend and backend responsibilities separate.

Avoid putting the entire application into one enormous source file.

---

# PART 25 — DOCUMENTATION

Create a complete README.md containing:

1. Project name.
2. Product description.
3. Problem statement.
4. Target users.
5. Main features.
6. Technology stack.
7. Architecture overview.
8. Folder structure.
9. Installation instructions.
10. Backend setup.
11. Frontend setup.
12. Environment variable configuration.
13. AI provider setup.
14. Local development commands.
15. API endpoint documentation.
16. Testing instructions.
17. Deployment instructions.
18. Known limitations.
19. Future improvements.
20. Responsible AI and privacy considerations.

Include an architecture diagram using Mermaid if appropriate.

Create an `.env.example` file.

Never include real API keys in the repository.

---

# PART 26 — DEPLOYMENT REQUIREMENTS

Prepare the application for public deployment.

Frontend:
- Vercel or equivalent.

Backend:
- Render or equivalent.

Ensure:

- Correct API base URL configuration.
- CORS configuration.
- Environment variables.
- Health-check endpoint.
- Production build.
- Error handling.
- No localhost-only API references in production.
- No exposed credentials.

The application must be accessible through a public URL.

A judge should be able to open it without creating an account.

Provide a clear deployment guide.

Do not claim deployment is complete until it has actually been tested.

---

# PART 27 — ROUND 2 JUDGING PRIORITIES

Build according to these priorities.

### Core workflow end-to-end — 30%

The entire process must work:
Input → Analysis → Brief → Checklist → Questions → Export.

### Technical depth and reliability — 25%

Demonstrate:
- Real AI integration.
- Structured output.
- Evidence validation.
- Error handling.
- Proper backend architecture.
- Testing.

### Progress against plan — 20%

Implement the essential features rather than spending time on unrelated additions.

### Three major improvements — 15%

The product should demonstrate meaningful improvements such as:

1. Evidence-backed requirement extraction and conservative classification.
2. Potential contradiction and dependency detection.
3. Editable structured briefs with prioritised clarification questions.

### Usability — 10%

The product should be understandable and usable without a walkthrough.

---

# PART 28 — DEVELOPMENT EXECUTION INSTRUCTIONS

Follow these instructions carefully.

## Phase 1 — Inspect and plan

Before coding:

1. Inspect the existing project files, if any.
2. Identify the current environment.
3. Check installed dependencies.
4. Finalise the folder structure.
5. Define the JSON schema.
6. Define API contracts.
7. Plan the frontend components.
8. Plan backend services.
9. Identify required environment variables.

Do not delete working code without a reason.

## Phase 2 — Build backend

Implement:

1. FastAPI application.
2. Health endpoint.
3. Request validation.
4. AI provider integration.
5. Structured prompts.
6. Pydantic response schemas.
7. Analysis service.
8. Brief generation.
9. Question generation.
10. Error handling.
11. Tests.

Verify the backend before moving on.

## Phase 3 — Build frontend

Implement:

1. Design system.
2. Landing page.
3. Request input.
4. Sample request.
5. Loading state.
6. Analysis results.
7. Classification filters.
8. Evidence display.
9. Project brief.
10. Editing controls.
11. Checklist.
12. Client questions.
13. Copy and download.
14. Responsive design.

## Phase 4 — Integration

Connect the React frontend to FastAPI.

Verify that:

- Input reaches the backend.
- Backend calls the real AI provider.
- Structured results reach the frontend.
- Every section renders correctly.
- Editing works.
- Copying works.
- Downloading works.
- Errors are handled.

## Phase 5 — Testing

Run all eight test scenarios.

Fix errors.

Check edge cases.

Test on desktop and mobile screen sizes.

## Phase 6 — Final polish

Improve:

- Visual consistency.
- Loading indicators.
- Error messages.
- Empty states.
- Responsive behaviour.
- Accessibility.
- Documentation.

## Phase 7 — Deployment preparation

Prepare:

- Production frontend.
- Production backend.
- Environment variables.
- CORS.
- Deployment configuration.
- Public repository.
- README.
- Testing evidence.

---

# PART 29 — STRICT DEVELOPMENT RULES

These rules are mandatory.

1. Do not produce a static mockup and call it a working application.
2. Do not simulate AI responses with hardcoded results.
3. Do not use fake loading animations that return predetermined findings.
4. Do not hardcode sample analysis as the actual AI output.
5. Do not expose API keys.
6. Do not invent client requirements.
7. Do not silently ignore errors.
8. Do not leave important buttons non-functional.
9. Do not use placeholder pages instead of implementing required functionality.
10. Do not sacrifice core functionality for animations.
11. Do not create unnecessary authentication.
12. Do not claim a feature is complete unless it has been implemented and tested.
13. Keep the code readable and modular.
14. Explain important technical decisions.
15. Prefer reliable, maintainable implementation over unnecessary complexity.

If an external API requires a key, implement the real integration and provide clear instructions for configuring the key.

If no key is available during development, provide a clearly labelled development fallback that is never misrepresented as real AI analysis. Keep the real AI integration ready for configuration.

---

# PART 30 — FINAL DELIVERABLES

At completion, provide:

1. Complete frontend source code.
2. Complete backend source code.
3. Real AI API integration.
4. Structured AI analysis.
5. Confirmed/unclear/missing classification.
6. Evidence-backed findings.
7. Vague language detection.
8. Potential contradiction detection.
9. Dependency identification.
10. Project brief generator.
11. Editable deliverables checklist.
12. Prioritised client questions.
13. Copy functionality.
14. Download functionality.
15. Responsive interface.
16. Error handling.
17. Backend tests.
18. README documentation.
19. Environment example file.
20. Deployment instructions.
21. Public GitHub repository preparation.
22. A list of known limitations.
23. A list of features completed.
24. A list of remaining improvements.

---

# FINAL INSTRUCTION

Build BriefReady as a complete, real, AI-powered software product.

Your objective is not to create the most complicated application.

Your objective is to create the most reliable and useful solution to the problem.

The three principles that must guide every decision are:

ACCURACY:
Never invent requirements or misclassify assumptions.

TRACEABILITY:
Show exactly where findings came from in the original client request.

ACTIONABILITY:
Give users a structured brief, actionable checklist and useful client questions they can actually use.

The final experience should make a freelancer think:

"I finally understand what my client wants, what I still need to ask, and what I need to deliver."

Start by inspecting the existing development environment and creating the implementation plan.

Then build the application in phases.

Do not stop after producing a plan or a frontend mockup. Continue with actual implementation, integration, testing and deployment preparation.

At every phase, report:
- What you implemented.
- Which files you created or modified.
- How to run it.
- How to test it.
- What remains incomplete.

If you encounter a technical problem, diagnose it and attempt to fix it rather than silently skipping the feature.

The finished application must be suitable for demonstration to CodeUnited India 2026 Round 2 judges.

PROJECT: BRIEFREADY
TEAM: VMAX
TAGLINE: CLARIFY BEFORE YOU CREATE.