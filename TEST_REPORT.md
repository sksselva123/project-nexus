# PROJECT NEXUS — Test Report

Date: 2026-12-05 (build verified 2026-12-04/05)
Environment: Python 3.12.3, Node v24.22.1 / npm 10.9.4, Linux VM.
AI mode during tests: **DEMO MODE** — Ollama was not installed/running
(`GET /api/llm/status` → `{"mode":"demo","model":"llama3.2","available":false}`).
All agent outputs in tests are therefore deterministic demo output, labelled as such.

## 1. Backend unit / API tests (pytest)

Command:
```bash
cd backend
python3 -m pip install -r requirements.txt   # NOTE: system pip is PEP 668-blocked;
                                             # a venv was used instead (see §4)
.venv/bin/python -m pytest tests/ -v
```

Result: **10 passed in 1.78 s** (35 warnings — deprecation warnings for
`datetime.utcnow()` and `ast.Num`, plus a PyJWT short-key warning for the
default dev secret; none affect functionality).

Tests cover:
- `test_health` — `/api/health` → 200
- `test_register_login_me` — register → login → `/api/auth/me`
- `test_unauth` (in suite) — protected route without token → 401
- `test_create_task_planning` — create task → ≥4 planned subtasks
- `test_run_task_completes` — run → status `completed`, progress 100
- `test_calculator` — `2+3*4` → `14`
- `test_summarize` — extractive summary returned
- `test_csv_analyze` — CSV upload analysed
- `test_dashboard_stats_real` — stats match DB counts
- `test_report_download` — generated report downloads

## 2. Live server smoke test (uvicorn, port 8000, temp DB)

Command (temp DB, so the shipped demo DB was not polluted):
```bash
cd backend
NEXUS_DB_PATH=/tmp/nexus_smoke.db .venv/bin/python -m uvicorn app.main:app --port 8000
```

Verified with curl:
- `GET /api/health` → `{"status":"ok","mode":"demo","db":"ok"}`
- `GET /api/llm/status` → `{"mode":"demo","model":"llama3.2","ollama_url":"http://localhost:11434","available":false}`
- `POST /api/auth/login` (demo@nexus.ai / Demo1234) → 200, token length 189
- `GET /api/dashboard/stats` → `total_tasks: 3, completed_tasks: 3, total_agents: 5,
  tasks_by_status: {"completed": 3}, tasks_by_agent: 5 agents × 3, daily_tasks: 7 days`
  (seed data — real SQL counts, after the stats-endpoint fix in §5)
- `POST /api/tasks` `{"goal":"Analyse the sales dataset and create a project report"}`
  → id 4, type `report`, 5 subtasks
- `POST /api/tasks/4/run` → `status: completed, progress: 100, reports: 3` (md + txt + pdf)
- `POST /api/tools/calculator` `{"expression":"2+3*4"}` → `{"result":14}`
- `GET /api/reports/{id}/download` → HTTP 200, `content-type: application/pdf`,
  file starts `%PDF-1.4` (valid, openable PDF)
- Approval flow (earlier run): goal *"Delete old files and share the report
  externally"* → paused `awaiting_approval, approval_required: 1`; after
  `POST /api/tasks/{id}/approve` → `completed, progress: 100`

## 3. Direct API re-check (TestClient, temp DB)

- `POST /api/tools/csv-analyze` with `sample_data/sample.csv` → 200,
  `rows: 10`, columns `date, product, region, units, price, revenue`,
  numeric stats e.g. `units mean 101.5, median 102.5, min 55, max 150`
- `POST /api/tools/summarize` → 200, 3-sentence extractive summary
- `GET /api/agents` → 200, 5 agents
- `GET /api/dashboard/stats` without token → **401**

Note: an earlier curl attempt at `/api/tools/csv-analyze` printed nothing —
that was a shell-piping artefact in the test command, not an API failure;
the re-check above (and the pytest test) both return 200 with full stats.

## 4. Frontend build

Command:
```bash
cd frontend
npm install        # 168 packages added, no errors
npm run build
```

Result: **build succeeded in 6.23 s**
```
dist/index.html                    0.47 kB
dist/assets/index-dtotjNnG.css    14.23 kB
dist/assets/index-DTuf_INh.js    618.49 kB
✓ built in 6.23s
```
Only warning: chunk >500 kB (Recharts bundle) — cosmetic, not an error.
No dev server was left running.

## 5. Issues found and fixed during integration

1. **Dashboard stats shape mismatch** — backend returned `tasks_by_status` as a
   list, `pending_tasks = total - completed`, and no `running_tasks` /
   `failed_tasks` / `total_agents` / `total_files` / `total_reports`, while the
   frontend charts/stat cards expect a dict + those fields. Fixed in
   `backend/app/main.py`: stats now return a `tasks_by_status` dict, exact
   per-status counts, `daily_tasks` with a `completed` field, and real
   agent/file/report totals. `frontend/src/components/Charts.jsx` was also made
   tolerant of both dict and list shapes.
2. **Report download filename** — `get_task_full()` now adds `filename`
   (basename of the stored path) to each report, so the frontend download
   button saves a properly-named file.
3. **PEP 668 pip block** — `python3 -m pip install -r requirements.txt` fails
   on system pip (`externally-managed-environment`). Use the venv:
   `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
   (documented in README).
4. **FastAPI / opentelemetry clash** — `fastapi==0.115.12` and `httpx==0.28.1`
   are pinned in `requirements.txt` (unpinned FastAPI 0.165.1 failed with
   `get_logger() takes 1 positional argument but 3 were given`).
5. **Lifespan bug** — `lifespan` was defined but not passed to `FastAPI(...)`,
   so a fresh live server never created tables. Fixed; health now checks the
   `users` table.
6. **Stale server on port 8000** — a leftover uvicorn from an earlier smoke
   test held the port and reported `db: "error"` after its temp DB was deleted.
   Killed (PID 4327, then 4451); a fresh server on a clean DB then reported
   `db: "ok"` and demo login succeeded. No servers were left running at the
   end of testing.

## 6. Clean demo state

After testing, `backend/nexus.db` was deleted and regenerated by starting the
server once on a fresh DB, so the shipped database contains only the seed:
demo user, 5 agents, 3 completed sample tasks, memory entries.
`backend/outputs/` and `backend/uploads/` were cleared. No servers left running.

## 7. Not tested end-to-end in a browser

The frontend was build-tested, not click-tested against a live backend in a
browser (no live-browser session in this environment). All API calls it makes
were verified individually above; run `npm run dev` with the backend on
port 8000 to exercise the UI.
