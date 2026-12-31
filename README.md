# CVScope — AI Mock Interview Prep Platform

Hey! This is **CVScope**, a full-stack project I built to practice job interviews using my own CV and target job descriptions. Instead of practicing with generic question lists, you upload your resume, save the role you're aiming for, and have an AI interviewer ask questions tailored to both — over text **and** live voice (speech-to-text + text-to-speech).

When the interview finishes, it generates a structured report with your technical score, skill-by-skill breakdown, strengths/weaknesses, and a separate communication score for the intro answers.

---

## Features

- **Auth & Per-User Data**: Register/login with Argon2 password hashing (`pwdlib`) and JWT tokens. Each user only sees their own profile, target jobs, and interviews.
- **Candidate Profile & CV Upload**: Save skills, career description, and upload a PDF resume (validated for `.pdf` extension, `%PDF-` header, size limit, and readability before saving). Text is extracted automatically with `pypdf`.
- **Target Job Management**: Full CRUD (create, view, edit, delete) for roles you want to prepare for, including seniority level, required skills, and responsibilities.
- **AI Interview Workflow (LangGraph + Groq)**:
  - Starts with 3 natural intro questions (evaluated for **communication**: clarity, fluency, confidence, relevance, structure).
  - Moves to main technical/behavioral questions (10 to 30 questions) tailored to your CV, job description, and experience level.
  - Asks a focused follow-up question automatically when an answer scores below 60 (up to 1 follow-up per main question).
  - Uses PostgreSQL checkpointing so you can pause/refresh and **resume** an in-progress interview anytime.
  - Generates a final report with an automatic fallback calculation if the LLM ever returns invalid JSON.
- **Voice Mode (Local STT + TTS)**:
  - **Speech-to-Text**: Uses `faster-whisper` (`base.en`, CPU `int8`) to transcribe your recorded answers.
  - **Text-to-Speech**: Streams AI questions sentence-by-sentence using `kokoro` (`af_heart`) as WAV audio chunks over NDJSON, with word-by-word text sync on the frontend.
  - Includes a live waveform visualizer and simple silence detection so you can talk hands-free.
- **Interview History**: View active/pending and completed interviews, track progress, check average stats, delete old runs, or open any past report modal.

---

## Tech Stack

| Layer | Tools |
| --- | --- |
| Backend | FastAPI, Uvicorn, SQLAlchemy, Alembic, Pydantic v2 |
| Database | PostgreSQL (app tables + LangGraph checkpoints) |
| Auth | PyJWT, Argon2 (`pwdlib`) |
| AI Orchestration | LangGraph, `langchain-groq` |
| Speech | `faster-whisper` (STT), `kokoro` (TTS), PyAV, NumPy |
| PDF Parsing | `pypdf` |
| Frontend | Vanilla HTML, CSS, JavaScript (`fetch` + ReadableStream) |

---

## High-Level Design (HLD)

I kept the architecture simple with 4 clear layers so it's easy to follow and modify:

```text
┌──────────────────────────────────────────────────────────┐
│  Frontend (HTML / CSS / JS on port 5500)                 │
│  api.js  |  auth.js  |  profile.js  |  target-job.js     │
│  interview.js  +  interview-voice.js  |  history.js      │
└─────────────────────────┬────────────────────────────────┘
                          │ REST JSON / Multipart / NDJSON Stream
                          ▼
┌──────────────────────────────────────────────────────────┐
│  API Layer (FastAPI Routers + Pydantic DTOs)             │
│  /user   |   /profile   |   /job   |   /interview        │
└─────────────────────────┬────────────────────────────────┘
                          │
                          ▼
┌──────────────────────────────────────────────────────────┐
│  Service & Repository Layer                              │
│  user / profile / target_job controllers                 │
│  interview: controller.py -> service.py -> repository.py │
└───────────────┬──────────────────────────┬───────────────┘
                │                          │
                ▼                          ▼
┌──────────────────────────┐  ┌────────────────────────────┐
│  PostgreSQL              │  │  AI & Speech Layer         │
│  App tables + LangGraph  │  │  LangGraph workflow (Groq) │
│  checkpoint tables       │  │  Whisper STT + Kokoro TTS  │
└──────────────────────────┘  └────────────────────────────┘
```

### How an interview flows end-to-end
1. User creates an interview (`POST /interview/create`) picking a target job, experience level, and question count.
2. Frontend opens an NDJSON stream (`POST /interview/stream` with `action: "start"`).
3. LangGraph runs `first_question`, streams tokens -> backend chunks them into sentences -> Kokoro turns each sentence into WAV audio -> frontend plays them in order and syncs the text.
4. Graph pauses at `wait_for_answer` using LangGraph's `interrupt()` and saves state to Postgres.
5. User replies by typing or speaking (`POST /interview/transcribe` -> Whisper returns transcript -> frontend sends `action: "answer"` with a `submission_id` so retries don't duplicate answers).
6. Graph routes intro answers to `evaluate_communication` and main answers to `evaluate_answer` -> `decision` node chooses `follow_up`, `next_question`, or `final_report`.
7. When `question_count` is reached, `final_report` saves the report, marks the interview `completed`, and the UI shows the full report.

---

## Low-Level Design (LLD) Choices

To avoid one giant messy file per feature, I applied a few straightforward patterns:

- **Controller -> Service -> Repository** (in `backend/src/interview/`):
  - `router.py`: defines HTTP routes and Pydantic input validation.
  - `controller.py`: thin public facade so routes stay simple.
  - `service.py`: interview workflow, streaming, audio validation, and state mapping.
  - `repository.py`: all SQLAlchemy queries in one place (including a single `GROUP BY` subquery for interview history to avoid N+1 queries).
- **Schema Validation**: Pydantic DTOs for API inputs/outputs and AI JSON responses (`EvaluationResponse`, `CommunicationEvaluationResponse`).
- **Centralized Config**: `src/utils/settings.py` loads `.env` once using `pydantic-settings` and shares `settings` across DB, JWT, and Groq LLM setup.
- **Thread-Safe Lazy Singletons**: Whisper and Kokoro models in `src/ai/speech.py` are loaded once using a `threading.Lock` so requests don't reload heavy models.
- **Idempotent Answer Submissions**: Every answer carries a client-generated `submission_id`. If a request drops and retries, the backend returns the saved message/next question instead of evaluating the same answer twice.
- **Fallback Report & JSON Guards**: If Groq returns bad JSON during evaluation or final report generation, the node catches it cleanly and falls back to calculated skill averages instead of crashing the session.

---

## Project Structure

```text
cvscope/
├── .env                          # Local secrets & DB URL (not committed)
├── requirements.txt              # Python dependencies
├── backend/
│   ├── main.py                   # FastAPI entry point, CORS, Whisper startup lifespan
│   ├── alembic.ini               # Alembic config
│   ├── migrations/               # Database migration history
│   └── src/
│       ├── utils/
│       │   ├── settings.py       # Pydantic settings (.env loader)
│       │   └── db.py             # SQLAlchemy engine, SessionLocal, get_db
│       ├── user/                 # Register, login, Argon2 hashing, JWT auth guard
│       ├── profile/              # Profile upsert, PDF validation & text extraction
│       ├── target_job/           # Target job CRUD with per-user ownership checks
│       ├── interview/
│       │   ├── models.py         # SQLAlchemy tables for interviews & reports
│       │   ├── dtos.py           # Request/response schemas
│       │   ├── router.py         # FastAPI endpoints
│       │   ├── controller.py     # Thin facade calling service.py
│       │   ├── service.py        # Business logic, streaming & LangGraph calls
│       │   └── repository.py     # DB queries (history, evaluations, reports)
│       └── ai/
│           ├── llm.py            # Shared Groq ChatGroq client
│           ├── state.py          # InterviewState TypedDict
│           ├── streaming.py      # LangGraph custom token streaming helper
│           ├── graph.py          # StateGraph build & Postgres checkpointer
│           ├── speech.py         # Faster-Whisper STT & Kokoro TTS helpers
│           ├── schemas/
│           │   └── evaluation.py # Pydantic schemas for AI JSON outputs
│           └── nodes/            # Individual LangGraph nodes
│               ├── question_generator.py
│               ├── wait_for_answer.py
│               ├── answer_evaluator.py
│               ├── decision_node.py
│               ├── follow_up_generator.py
│               ├── next_question_generator.py
│               └── report_generator.py
└── frontend/
    ├── index.html                # Landing page
    ├── html/                     # App pages (login, signup, dashboard, profile, target-job, interview, history)
    ├── css/                      # Stylesheets (style.css, responsive.css, interview-history.css)
    └── js/
        ├── api.js                # Shared fetch wrapper & JWT header helper
        ├── auth.js               # Login & signup form handling
        ├── profile.js            # Profile save/load + CV upload
        ├── target-job.js         # Target job CRUD UI
        ├── interview.js          # Interview setup, NDJSON stream, Q&A & report UI
        ├── interview-voice.js    # TTS playback, waveform visualizer, VAD & STT upload
        └── interview-history.js  # Active/completed cards, stats & report modal
```

---

## Setup & How to Run Locally

### 1. Prerequisites
- Python 3.12+
- PostgreSQL running locally (with a database created for CVScope)
- A Groq API key (`GROQ_API_KEY`)
- VS Code Live Server (or any static server on port `5500` so CORS and microphone permissions work on `localhost`)

### 2. Clone & install dependencies
```bash
git clone <your-repo-url>
cd cvscope

python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt
```

> First run will download the `faster-whisper` (`base.en`) and `kokoro` model weights automatically, so give it a minute and make sure you have internet access.

### 3. Create your `.env` file
Create a `.env` file in the project root:

```env
DATABASE_URL=postgresql+psycopg://username:password@localhost:5432/cvscope
SECRET_KEY=replace-with-a-strong-random-secret
ALGORITHM=HS256
EXP_TIME=60
GROQ_API_KEY=your-groq-api-key

# Optional: welcome email on signup (Gmail App Password or any SMTP server)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM_EMAIL=your-email@gmail.com
SMTP_USE_TLS=true
```

> Note: `EXP_TIME` is in minutes. If you leave the `SMTP_*` values blank, signup still works normally and simply skips sending the welcome email. If you use `postgresql://...` with `psycopg`, make sure the driver matches what SQLAlchemy and `psycopg_pool` expect in your environment.

### 4. Run database migrations (optional if creating fresh)
```bash
cd backend
alembic upgrade head
```
*(Tables missing on first startup are also created via `Base.metadata.create_all(engine)` in `backend/main.py`.)*

### 5. Start the backend
```bash
cd backend
uvicorn main:app --reload
```
The API will be available at `http://127.0.0.1:8000` and interactive Swagger docs at `http://127.0.0.1:8000/docs`.

### 6. Start the frontend
Open `frontend/` with VS Code Live Server (on `http://127.0.0.1:5500` or `http://localhost:5500`), or run:
```bash
cd frontend
python3 -m http.server 5500
```
Then visit `http://127.0.0.1:5500/index.html`.

---

## Main API Endpoints

| Group | Method & Path | What it does |
| --- | --- | --- |
| User | `POST /user/register` | Create a new account |
| User | `POST /user/login` | Login and get JWT token |
| Profile | `POST /profile/save` | Save skills, description, and optional PDF CV |
| Profile | `GET /profile/me` | Fetch current user's profile |
| Target Job | `POST /job/create` | Add a target job |
| Target Job | `GET /job/all_jobs` | List user's target jobs |
| Target Job | `PUT /job/update_job/{target_job_id}` | Update a target job |
| Target Job | `DELETE /job/delete_job/{target_job_id}` | Delete a target job |
| Interview | `POST /interview/create` | Create a pending interview |
| Interview | `POST /interview/start` | Start interview (non-streaming JSON) |
| Interview | `POST /interview/message` | Submit answer (non-streaming JSON) |
| Interview | `POST /interview/stream` | Start or answer with NDJSON + TTS audio stream |
| Interview | `POST /interview/transcribe` | Upload recorded audio -> Whisper transcript |
| Interview | `GET /interview/resume/{interview_id}` | Load active question & chat history |
| Interview | `GET /interview/history` | List pending, in-progress, and completed interviews |
| Interview | `GET /interview/report/{interview_id}` | Fetch final technical + communication report |
| Interview | `POST /interview/end/{interview_id}` | Cancel an in-progress interview |
| Interview | `DELETE /interview/{interview_id}` | Delete an interview |

---

## Notes & What I Want to Improve Next

- Some sidebar items (`Resume Analysis`, `Skill Gap Analysis`, `Progress Tracking`, `Settings`) are still UI placeholders for future sprints.
- `API_BASE_URL` is currently set to `http://127.0.0.1:8000` in `frontend/js/api.js` — easy to swap when deploying.
- Next up: add automated pytest tests with a mocked LLM + test SQLite/Postgres DB, plus finish the Resume Analysis and Skill Gap pages.

---

## Troubleshooting

- **Microphone won't start**: Browsers block `getUserMedia` on `file://` URLs. Always open the frontend over `http://localhost:5500` or `http://127.0.0.1:5500`.
- **Whisper fails to load on startup**: Check the server logs — the API still boots in text mode, and voice transcription returns `503` until Whisper is available.
- **CORS errors**: Make sure the frontend origin is one of the allowed origins in `backend/main.py` (`localhost:5500`, `127.0.0.1:5500`, or `0.0.0.0:5500`).
- **401 Unauthorized / Session expired**: Your JWT expired after `EXP_TIME` minutes — just log in again.
