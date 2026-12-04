# PROJECT NEXUS — Autonomous AI Agent Platform

A full-stack, B.Tech (Information Technology) final-year project. A user enters a goal
in natural language; Nexus plans it, assigns five specialised AI agents, executes
real tools, monitors the workflow live, asks for human approval before sensitive
actions, and produces downloadable reports.

> **AI mode:** Nexus tries a free local LLM through **Ollama** (`llama3.2`).
> If Ollama is not running, every agent response is clearly labelled
> **DEMO MODE** — a deterministic, rule-based fallback. Demo output is never
> presented as a real LLM response. See `GET /api/llm/status`.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite 5, Tailwind CSS 3, Recharts, react-router-dom |
| Backend | Python 3.12, FastAPI, Uvicorn |
| Database | SQLite (stdlib `sqlite3`, no ORM magic) |
| AI | Ollama (free, local) + deterministic demo-mode fallback |
| Agents | Custom Python orchestration (planner → agents → verification) |
| Auth | PBKDF2-HMAC-SHA256 password hashing + JWT (PyJWT) |
| Outputs | Markdown / TXT / CSV / PDF (reportlab, with a pure-Python PDF fallback) |

## Features

1. **AI Command Center** — chat-style goal input with example goals.
2. **Intelligent Task Planner** — classifies a goal (research / report / analysis /
   summarise / presentation / calculation / general) and splits it into 4–7
   subtasks with dependencies, order and an assigned agent.
3. **Multi-Agent System** — Research, Planning, Writing, Analysis, Verification.
4. **Tool Execution Engine** — safe AST calculator, document/PDF reader,
   extractive summariser, CSV analyser, report generator, file manager.
   **Never executes arbitrary shell commands from user input.**
5. **Memory System** — tasks, results, preferences and execution history in SQLite.
6. **Live Workflow Monitor** — active agent, current task, progress %, logs
   (the Command Center polls the task every 2 s while it runs).
7. **Human Approval** — goals containing sensitive actions (write / delete /
   external / share) pause as `awaiting_approval` until approved or rejected.
8. **Output Generator** — downloadable PDF, TXT and Markdown reports per task.
9. **Dashboard** — real database statistics (never hardcoded), Recharts
   bar / pie / line charts, recent tasks and agent activity.
10. **Authentication** — register, login, logout, PBKDF2 + JWT, protected routes.

## Project structure

```
project-nexus/
├── README.md  TEST_REPORT.md  .env.example  .gitignore
├── docs/ARCHITECTURE.md          # architecture + ER diagrams (Mermaid), API table
├── backend/
│   ├── requirements.txt  run.py
│   ├── app/  main.py  database.py  auth.py  schemas.py  planner.py
│   │        agents.py  tools.py  llm.py  outputs.py  seed.py
│   ├── tests/test_api.py
│   └── sample_data/  sample.csv  sample.txt  sample.md
└── frontend/
    ├── package.json  vite.config.js  tailwind.config.js  index.html
    └── src/  main.jsx  App.jsx  api.js  index.css
             pages/  components/
```

## Quick start

### Prerequisites
Python 3.10+, Node.js 18+, npm. Optional: [Ollama](https://ollama.com)
(`ollama pull llama3.2` then `ollama serve`) for real local-LLM mode.

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env          # optional; defaults work out of the box
python run.py                    # → http://localhost:8000
# API docs: http://localhost:8000/docs
```

> On systems where system pip is PEP 668-blocked, always use the venv above.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev                      # → http://localhost:5173
# production build:
npm run build && npm run preview
```

The Vite dev server proxies `/api` to `http://localhost:8000`, so no CORS
setup is needed in development.

### 3. Demo login

| | |
|---|---|
| Email | `demo@nexus.ai` |
| Password | `Demo1234` |

The demo account is seeded on first startup, together with 5 agents,
3 completed sample tasks and memory entries. Or register a new account.

## Try it (demo script for a viva / presentation)

1. Log in as the demo user → Dashboard shows **real** counts from SQLite.
2. Command Center → click *“Research the future of renewable energy”* → **Create Task**.
3. Click **Run** — watch the subtask timeline, progress bar and live logs as
   Research → Planning → Writing → Analysis → Verification run in order.
4. Download the generated **PDF / TXT / Markdown** report from the task.
5. Try a sensitive goal — *“Delete old files and share the report externally”* —
   it pauses for approval; approve it in the modal and it completes.
6. Files page → upload `backend/sample_data/sample.csv` → **Analyze** for
   row/column counts and numeric mean / median / min / max.
7. Tools on the Files page: calculator (`2+3*4` → `14`), text summariser,
   CSV analyser.

## API overview

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/health` | – | Status, AI mode, DB check |
| GET | `/api/llm/status` | – | `demo` / `ollama`, model, availability |
| POST | `/api/auth/register` | – | Register (201, returns token) |
| POST | `/api/auth/login` | – | Login (returns token) |
| GET | `/api/auth/me` | ✓ | Current user |
| POST | `/api/auth/logout` | ✓ | Logout |
| GET | `/api/dashboard/stats` | ✓ | Real counts, by-status, by-agent, daily, activity |
| GET | `/api/dashboard/activity` | ✓ | Recent execution logs |
| GET/POST | `/api/tasks` | ✓ | List / create (planner runs on create) |
| GET | `/api/tasks/{id}` | ✓ | Task + subtasks + logs + reports |
| POST | `/api/tasks/{id}/run` | ✓ | Run the orchestrator |
| POST | `/api/tasks/{id}/approve` | ✓ | Approve, then run to completion |
| POST | `/api/tasks/{id}/reject` | ✓ | Reject / cancel |
| GET | `/api/agents` | ✓ | 5 agents with completed-task counts |
| GET/POST | `/api/memory` | ✓ | Memory entries |
| POST | `/api/files/upload` | ✓ | Upload .txt/.md/.csv/.pdf (≤10 MB) |
| GET | `/api/files` | ✓ | List files |
| GET | `/api/files/{id}/download` | ✓ | Download |
| DELETE | `/api/files/{id}` | ✓ | Delete |
| POST | `/api/files/{id}/analyze` | ✓ | CSV analysis / text summary |
| POST | `/api/files/{id}/summarize` | ✓ | Summarise a file |
| GET | `/api/reports` | ✓ | List generated reports |
| GET | `/api/reports/{id}/download` | ✓ | Download a report |
| POST | `/api/tools/calculator` | ✓ | Safe AST calculator |
| POST | `/api/tools/summarize` | ✓ | Extractive summariser |
| POST | `/api/tools/csv-analyze` | ✓ | CSV statistics (multipart upload) |

Full table + diagrams: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)

## Environment variables

See [`.env.example`](.env.example): `JWT_SECRET`, `OLLAMA_URL`
(default `http://localhost:11434`), `OLLAMA_MODEL` (default `llama3.2`),
`NEXUS_DB_PATH`, `PORT`.

## Testing

```bash
cd backend
.venv/bin/python -m pytest tests/ -v
cd ../frontend
npm run build
```

Results are recorded in [`TEST_REPORT.md`](TEST_REPORT.md) (10 backend tests).

## Security notes

- Passwords are PBKDF2-HMAC-SHA256 hashed (`salt$hash`); never stored in plaintext.
- JWT (24 h) protects every route except register / login / health / LLM status.
- File uploads: allow-listed extensions, 10 MB limit, sanitised filenames,
  stored under `backend/uploads/` (never executed).
- The calculator parses with `ast` and only allows numbers and arithmetic
  operators; no `eval`, no shell, no user-supplied commands anywhere.
- Pydantic validates all request bodies.

## Known limitations

- Without Ollama installed/running, agent text is deterministic demo output,
  always labelled as such (`mode: "demo"`).
- Web research is an optional, key-free fetch and is not a substitute for a
  search API; the Research agent works from uploaded documents and built-in
  knowledge in demo mode.
- The SQLite database is single-file and single-writer — fine for a demo /
  college project, not for multi-user production scale.
