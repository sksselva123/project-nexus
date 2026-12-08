# PROJECT NEXUS — make it live on Vercel

Two Vercel projects, from the two import offers Vercel sent for
`sksselva123/project-nexus`. No code changes are needed beyond what is
already in this repo: `frontend/src/api.js` reads the backend URL from
`VITE_API_URL`, and `backend/pyproject.toml` tells Vercel where the
FastAPI app lives.

## 1. Backend project (deploy first)

- In Vercel, import `sksselva123/project-nexus`, choose the **backend**
  import offer, and set **Root Directory** to `backend`.
- Vercel reads `backend/requirements.txt` and `backend/pyproject.toml`
  (`[tool.vercel] entrypoint = "app.main:app"`). No adapter is needed —
  Vercel's Python runtime detects the FastAPI `app` automatically.
- Environment variables (Project Settings → Environment Variables):
  - `NEXUS_DB_PATH=/tmp/nexus.db` — SQLite must live in `/tmp` on
    Vercel; the file system elsewhere is read-only.
- `NEXUS_OUTPUTS_DIR=/tmp/nexus-outputs` and
  `NEXUS_UPLOADS_DIR=/tmp/nexus-uploads` — report and upload files
  also need `/tmp`, otherwise a task run crashes with a read-only
  file-system error when it tries to save its report.
  - `JWT_SECRET=<a long random string>` — do **not** leave the
    `dev-secret-change-me` default on a public link.
- Deploy, then open `https://<backend>.vercel.app/api/health` — it
  should return `{"status": "ok", "mode": "demo", "db": "ok"}`. The
  demo user (`demo@nexus.ai` / `Demo1234`) and the 3 sample tasks are
  seeded automatically on first start.

## 2. Frontend project

- Import the same repo again, choose the **frontend** import offer,
  and set **Root Directory** to `frontend`.
- Environment variable:
  - `VITE_API_URL=https://<backend>.vercel.app` (the URL from step 1,
    no trailing slash).
- Deploy, then open the frontend URL on a phone and log in with the
  demo account above.

## Honest limits of the live link

- **Data does not persist.** SQLite lives in `/tmp` and is wiped
  between serverless instances, so tasks, files and accounts created
  on the live link may disappear. The seeded demo data comes back on
  a cold start.
- **AI stays in demo mode**, exactly as locally — Ollama is not on
  Vercel, so generated text is the clearly-labelled deterministic
  demo text.
- **PDF download is untested live.** It works locally; verify it once
  on the live link before demoing it.
- For a real, persistent deployment (and real LLM text), the backend
  belongs on a host with a persistent disk or a hosted database, e.g.
  Render / Railway / Fly.io, with Ollama running somewhere reachable.
