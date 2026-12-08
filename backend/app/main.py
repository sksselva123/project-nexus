"""PROJECT NEXUS — FastAPI backend. All endpoints under /api."""
import json
import os
import re
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

# Import handling: works as `uvicorn app.main:app` from backend/ and as `python run.py`.
try:
    from app.agents import (analysis_agent, planning_agent, research_agent,
                           verification_agent, writing_agent)
    from app.auth import create_token, get_current_user, hash_password, verify_password
    from app.database import (get_connection, get_db_path, init_db,
                              row_to_dict, rows_to_dicts)
    from app.llm import generate, get_status as llm_status
    from app.outputs import save_report
    from app.planner import classify_goal, plan_tasks
    from app.schemas import (ApprovalRequest, CalculatorRequest, LoginRequest,
                             RegisterRequest, SummarizeRequest, TaskCreate)
    from app.seed import seed_if_empty
    from app.tools import (analyze_csv, calculate, generate_report_markdown,
                           read_document, summarize_text)
except ImportError:  # pragma: no cover - direct-module fallback
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from agents import (analysis_agent, planning_agent, research_agent,
                        verification_agent, writing_agent)
    from auth import create_token, get_current_user, hash_password, verify_password
    from database import (get_connection, get_db_path, init_db,
                          row_to_dict, rows_to_dicts)
    from llm import generate, get_status as llm_status
    from outputs import save_report
    from planner import classify_goal, plan_tasks
    from schemas import (ApprovalRequest, CalculatorRequest, LoginRequest,
                         RegisterRequest, SummarizeRequest, TaskCreate)
    from seed import seed_if_empty
    from tools import (analyze_csv, calculate, generate_report_markdown,
                       read_document, summarize_text)

BASE_DIR = Path(__file__).resolve().parent.parent  # backend/
# On Vercel serverless only /tmp is writable; set NEXUS_UPLOADS_DIR=/tmp/nexus-uploads there.
UPLOADS_DIR = Path(os.environ.get("NEXUS_UPLOADS_DIR") or (BASE_DIR / "uploads"))
ALLOWED_EXTS = {".txt", ".md", ".csv", ".pdf"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
SENSITIVE_KEYWORDS = ("write", "delete", "external", "share")


def _is_memory():
    return get_db_path() == ":memory:"


def _close(conn):
    if not _is_memory():
        try:
            conn.close()
        except Exception:
            pass


def _now():
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


@asynccontextmanager
async def lifespan(app):
    init_db()
    conn = get_connection()
    try:
        seed_if_empty(conn)
    finally:
        _close(conn)
    yield


app = FastAPI(title="PROJECT NEXUS", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- helpers ----------
def log_execution(conn, task_id, level, message):
    conn.execute(
        "INSERT INTO execution_logs (task_id, level, message) VALUES (?, ?, ?)",
        (task_id, level, message),
    )


def get_task_full(task_id, user_id):
    conn = get_connection()
    try:
        task = conn.execute(
            "SELECT * FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id)
        ).fetchone()
        if task is None:
            return None
        t = row_to_dict(task)
        t["subtasks"] = rows_to_dicts(
            conn.execute(
                "SELECT * FROM subtasks WHERE task_id = ? ORDER BY order_index", (task_id,)
            ).fetchall()
        )
        for s in t["subtasks"]:
            try:
                s["depends_on"] = json.loads(s.get("depends_on") or "[]")
            except Exception:
                s["depends_on"] = []
        t["logs"] = rows_to_dicts(
            conn.execute(
                "SELECT * FROM execution_logs WHERE task_id = ? ORDER BY id", (task_id,)
            ).fetchall()
        )
        t["reports"] = rows_to_dicts(
            conn.execute("SELECT * FROM reports WHERE task_id = ?", (task_id,)).fetchall()
        )
        for r in t["reports"]:
            r["filename"] = os.path.basename(r.get("path") or "")
        t["approvals"] = rows_to_dicts(
            conn.execute(
                "SELECT * FROM approvals WHERE task_id = ? ORDER BY id DESC", (task_id,)
            ).fetchall()
        )
        return t
    finally:
        _close(conn)


def _is_sensitive(goal: str) -> bool:
    g = (goal or "").lower()
    return any(re.search(rf"\b{re.escape(k)}\b", g) for k in SENSITIVE_KEYWORDS)


def _run_agent(agent_name, goal, context, csv_data=None, draft=""):
    if agent_name == "Research Agent":
        return research_agent(goal, context)
    if agent_name == "Planning Agent":
        return planning_agent(goal, context)
    if agent_name == "Writing Agent":
        return writing_agent(goal, context)
    if agent_name == "Analysis Agent":
        return analysis_agent(goal, csv_data=csv_data)
    if agent_name == "Verification Agent":
        return verification_agent(draft or context)
    # Fallback: research
    return research_agent(goal, context)


def run_orchestrator(task_id, user_id, skip_approval_check=False):
    """Run a task's subtasks in order and complete it (or pause for approval).
    Returns the full task dict."""
    conn = get_connection()
    try:
        task = conn.execute(
            "SELECT * FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id)
        ).fetchone()
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        task = row_to_dict(task)
        goal = task["goal"]

        # --- Approval gate ---
        if not skip_approval_check and _is_sensitive(goal):
            existing = conn.execute(
                "SELECT * FROM approvals WHERE task_id = ? AND status = 'pending'",
                (task_id,),
            ).fetchone()
            if existing is None:
                conn.execute(
                    "INSERT INTO approvals (task_id, user_id, reason, status) VALUES (?, ?, ?, 'pending')",
                    (task_id, user_id,
                     f"Goal contains a sensitive keyword (write/delete/external/share): '{goal}'"),
                )
            conn.execute(
                "UPDATE tasks SET status='awaiting_approval', approval_required=1, "
                "approval_status='pending', updated_at=? WHERE id = ?",
                (_now(), task_id),
            )
            conn.commit()
            log_execution(conn, task_id, "warning",
                          f"Task paused for approval: sensitive action detected in goal '{goal}'")
            conn.commit()
            return get_task_full(task_id, user_id)

        # --- Run subtasks in order ---
        conn.execute(
            "UPDATE tasks SET status='running', updated_at=? WHERE id = ?",
            (_now(), task_id),
        )
        conn.commit()
        subtasks = rows_to_dicts(
            conn.execute(
                "SELECT * FROM subtasks WHERE task_id = ? ORDER BY order_index", (task_id,)
            ).fetchall()
        )
        outputs = {}
        draft = ""
        total = len(subtasks) or 1
        for i, sub in enumerate(subtasks):
            conn.execute("UPDATE subtasks SET status='running' WHERE id = ?", (sub["id"],))
            conn.execute(
                "INSERT INTO executions (task_id, agent, action, status) VALUES (?, ?, ?, 'running')",
                (task_id, sub["agent"], sub["title"]),
            )
            log_execution(conn, task_id, "info",
                          f"Starting subtask: {sub['title']} ({sub['agent']})")
            conn.commit()
            try:
                result = _run_agent(sub["agent"], goal, context=draft or goal, draft=draft)
                output = result.get("output", "")
            except Exception as e:
                output = f"Agent {sub['agent']} failed: {e}"
                log_execution(conn, task_id, "error", output)
            outputs[sub["agent"]] = output
            if sub["agent"] == "Writing Agent":
                draft = output
            conn.execute(
                "UPDATE subtasks SET status='completed', result=? WHERE id = ?",
                (output, sub["id"]),
            )
            conn.execute(
                "UPDATE executions SET status='completed' WHERE task_id=? AND agent=? AND action=?",
                (task_id, sub["agent"], sub["title"]),
            )
            conn.execute(
                "UPDATE agents SET tasks_completed = tasks_completed + 1 WHERE name = ?",
                (sub["agent"],),
            )
            progress = int(((i + 1) / total) * 90)
            conn.execute(
                "UPDATE tasks SET progress=?, updated_at=? WHERE id = ?",
                (progress, _now(), task_id),
            )
            log_execution(conn, task_id, "info",
                          f"Completed subtask: {sub['title']} ({sub['agent']})")
            conn.commit()

        # --- Generate reports ---
        sections = {
            "Research": outputs.get("Research Agent", ""),
            "Plan": outputs.get("Planning Agent", ""),
            "Analysis": outputs.get("Analysis Agent", ""),
            "Draft": outputs.get("Writing Agent", ""),
            "Verification": outputs.get("Verification Agent", ""),
        }
        markdown = generate_report_markdown(goal, sections)
        summary = (outputs.get("Writing Agent", "") or markdown)[:500]
        for fmt in ("md", "txt", "pdf"):
            path, filename = save_report(task_id, user_id, goal, markdown, fmt)
            conn.execute(
                "INSERT INTO reports (task_id, user_id, title, format, path) VALUES (?, ?, ?, ?, ?)",
                (task_id, user_id, goal, fmt, path),
            )
        conn.execute(
            "UPDATE tasks SET status='completed', progress=100, result_summary=?, "
            "approval_status=COALESCE(approval_status, 'approved'), updated_at=? WHERE id = ?",
            (summary, _now(), task_id),
        )
        log_execution(conn, task_id, "info", f"Task completed: {goal}")
        conn.commit()
        return get_task_full(task_id, user_id)
    finally:
        _close(conn)


class MemoryRequest(BaseModel):
    key: str
    value: str


def _user_dict(user):
    return {"id": user["id"], "email": user["email"], "name": user.get("name")}


# ---------- Health / LLM ----------
@app.get("/api/health")
def health():
    try:
        mode = llm_status().get("mode", "demo")
    except Exception:
        mode = "demo"
    conn = get_connection()
    try:
        conn.execute("SELECT 1 FROM users LIMIT 1").fetchone()
        db = "ok"
    except Exception:
        db = "error"
    finally:
        _close(conn)
    return {"status": "ok", "mode": mode, "db": db}


@app.get("/api/llm/status")
def llm_status_endpoint():
    return llm_status()


# ---------- Auth ----------
@app.post("/api/auth/register", status_code=201)
def register(payload: RegisterRequest):
    conn = get_connection()
    try:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (payload.email,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")
        cur = conn.execute(
            "INSERT INTO users (email, name, password_hash) VALUES (?, ?, ?)",
            (payload.email, payload.name, hash_password(payload.password)),
        )
        conn.commit()
        user_id = cur.lastrowid
        token = create_token(user_id, payload.email)
        return {"token": token, "user": {"id": user_id, "email": payload.email, "name": payload.name}}
    finally:
        _close(conn)


@app.post("/api/auth/login")
def login(payload: LoginRequest):
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (payload.email,)).fetchone()
        if row is None or not verify_password(payload.password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        token = create_token(row["id"], row["email"])
        return {"token": token, "user": {"id": row["id"], "email": row["email"], "name": row["name"]}}
    finally:
        _close(conn)


@app.get("/api/auth/me")
def me(user=Depends(get_current_user)):
    return _user_dict(user)


@app.post("/api/auth/logout")
def logout(user=Depends(get_current_user)):
    return {"ok": True}


# ---------- Dashboard ----------
@app.get("/api/dashboard/stats")
def dashboard_stats(user=Depends(get_current_user)):
    conn = get_connection()
    try:
        uid = user["id"]
        total = conn.execute("SELECT COUNT(*) FROM tasks WHERE user_id=?", (uid,)).fetchone()[0]
        def _count(status):
            return conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE user_id=? AND status=?", (uid, status)).fetchone()[0]
        completed = _count("completed")
        pending = _count("pending")
        running = _count("running")
        failed = _count("failed") + _count("cancelled")
        awaiting = _count("awaiting_approval")
        by_status_rows = rows_to_dicts(conn.execute(
            "SELECT status, COUNT(*) AS count FROM tasks WHERE user_id=? GROUP BY status", (uid,)).fetchall())
        by_status = {r["status"]: r["count"] for r in by_status_rows}
        by_agent = rows_to_dicts(conn.execute(
            """SELECT s.agent AS agent, COUNT(*) AS count FROM subtasks s
               JOIN tasks t ON t.id = s.task_id WHERE t.user_id=?
               GROUP BY s.agent""", (uid,)).fetchall())
        total_agents = conn.execute("SELECT COUNT(*) FROM agents").fetchone()[0]
        total_files = conn.execute("SELECT COUNT(*) FROM files WHERE user_id=?", (uid,)).fetchone()[0]
        total_reports = conn.execute("SELECT COUNT(*) FROM reports WHERE user_id=?", (uid,)).fetchone()[0]
        # Daily tasks last 7 days
        daily = []
        today = datetime.utcnow().date()
        for i in range(6, -1, -1):
            day = today - timedelta(days=i)
            c = conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE user_id=? AND date(created_at)=?",
                (uid, day.isoformat())).fetchone()[0]
            comp = conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE user_id=? AND status='completed' AND date(created_at)=?",
                (uid, day.isoformat())).fetchone()[0]
            daily.append({"date": day.isoformat(), "count": c, "completed": comp})
        recent = rows_to_dicts(conn.execute(
            """SELECT el.* FROM execution_logs el JOIN tasks t ON t.id = el.task_id
               WHERE t.user_id=? ORDER BY el.id DESC LIMIT 10""", (uid,)).fetchall())
        return {
            "total_tasks": total,
            "completed_tasks": completed,
            "pending_tasks": pending,
            "running_tasks": running,
            "failed_tasks": failed,
            "awaiting_approval_tasks": awaiting,
            "total_agents": total_agents,
            "total_files": total_files,
            "total_reports": total_reports,
            "tasks_by_status": by_status,
            "tasks_by_agent": by_agent,
            "daily_tasks": daily,
            "recent_activity": recent,
        }
    finally:
        _close(conn)


@app.get("/api/dashboard/activity")
def dashboard_activity(user=Depends(get_current_user)):
    conn = get_connection()
    try:
        rows = rows_to_dicts(conn.execute(
            """SELECT el.* FROM execution_logs el JOIN tasks t ON t.id = el.task_id
               WHERE t.user_id=? ORDER BY el.id DESC LIMIT 20""", (user["id"],)).fetchall())
        return rows
    finally:
        _close(conn)


# ---------- Tasks ----------
@app.get("/api/tasks")
def list_tasks(user=Depends(get_current_user)):
    conn = get_connection()
    try:
        rows = rows_to_dicts(conn.execute(
            "SELECT * FROM tasks WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall())
        return rows
    finally:
        _close(conn)


@app.post("/api/tasks", status_code=201)
def create_task(payload: TaskCreate, user=Depends(get_current_user)):
    task_type = classify_goal(payload.goal)
    plan = plan_tasks(payload.goal, task_type)
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO tasks (user_id, goal, type, status, progress, approval_required) VALUES (?, ?, ?, 'pending', 0, 0)",
            (user["id"], payload.goal, task_type),
        )
        task_id = cur.lastrowid
        for step in plan:
            conn.execute(
                "INSERT INTO subtasks (task_id, title, agent, status, order_index, depends_on) VALUES (?, ?, ?, 'pending', ?, ?)",
                (task_id, step["title"], step["agent"], step["order_index"],
                 json.dumps(step.get("depends_on", []))),
            )
        log_execution(conn, task_id, "info", f"Task created: {payload.goal} (type: {task_type})")
        conn.commit()
    finally:
        _close(conn)
    return get_task_full(task_id, user["id"])


@app.get("/api/tasks/{task_id}")
def get_task(task_id: int, user=Depends(get_current_user)):
    full = get_task_full(task_id, user["id"])
    if full is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return full


@app.post("/api/tasks/{task_id}/run")
def run_task(task_id: int, user=Depends(get_current_user)):
    full = get_task_full(task_id, user["id"])
    if full is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return run_orchestrator(task_id, user["id"])


@app.post("/api/tasks/{task_id}/approve")
def approve_task(task_id: int, payload: ApprovalRequest = None, user=Depends(get_current_user)):
    full = get_task_full(task_id, user["id"])
    if full is None:
        raise HTTPException(status_code=404, detail="Task not found")
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE approvals SET status='approved', decided_at=? WHERE task_id=? AND status='pending'",
            (_now(), task_id),
        )
        conn.execute(
            "UPDATE tasks SET approval_status='approved', updated_at=? WHERE id=?",
            (_now(), task_id),
        )
        conn.commit()
    finally:
        _close(conn)
    return run_orchestrator(task_id, user["id"], skip_approval_check=True)


@app.post("/api/tasks/{task_id}/reject")
def reject_task(task_id: int, payload: ApprovalRequest = None, user=Depends(get_current_user)):
    full = get_task_full(task_id, user["id"])
    if full is None:
        raise HTTPException(status_code=404, detail="Task not found")
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE approvals SET status='rejected', decided_at=? WHERE task_id=? AND status='pending'",
            (_now(), task_id),
        )
        conn.execute(
            "UPDATE tasks SET status='cancelled', approval_status='rejected', updated_at=? WHERE id=?",
            (_now(), task_id),
        )
        log_execution(conn, task_id, "warning", "Task rejected/cancelled by user")
        conn.commit()
    finally:
        _close(conn)
    return get_task_full(task_id, user["id"])


# ---------- Agents ----------
@app.get("/api/agents")
def list_agents(user=Depends(get_current_user)):
    conn = get_connection()
    try:
        agents = rows_to_dicts(conn.execute("SELECT * FROM agents ORDER BY id").fetchall())
        # tasks_completed counts from subtasks (completed) take precedence if higher
        for a in agents:
            c = conn.execute(
                "SELECT COUNT(*) FROM subtasks WHERE agent=? AND status='completed'",
                (a["name"],)).fetchone()[0]
            a["tasks_completed"] = max(a.get("tasks_completed") or 0, c)
        return agents
    finally:
        _close(conn)


@app.get("/api/agents/{agent_id}")
def get_agent(agent_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM agents WHERE id=?", (agent_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Agent not found")
        return row_to_dict(row)
    finally:
        _close(conn)


# ---------- Memory ----------
@app.get("/api/memory")
def list_memory(user=Depends(get_current_user)):
    conn = get_connection()
    try:
        return rows_to_dicts(conn.execute(
            "SELECT * FROM memory WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall())
    finally:
        _close(conn)


@app.post("/api/memory", status_code=201)
def add_memory(payload: MemoryRequest, user=Depends(get_current_user)):
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO memory (user_id, key, value) VALUES (?, ?, ?)",
            (user["id"], payload.key, payload.value),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM memory WHERE id=?", (cur.lastrowid,)).fetchone()
        return row_to_dict(row)
    finally:
        _close(conn)


# ---------- Files ----------
@app.post("/api/files/upload", status_code=201)
async def upload_file(file: UploadFile = File(...), user=Depends(get_current_user)):
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 10MB)")
    original = file.filename or "upload"
    ext = os.path.splitext(original)[1].lower()
    if ext not in ALLOWED_EXTS:
        raise HTTPException(status_code=400, detail=f"File type {ext} not allowed. Allowed: .txt .md .csv .pdf")
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", os.path.basename(original))
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    # Avoid collisions
    dest = UPLOADS_DIR / safe
    if dest.exists():
        stem, suffix = os.path.splitext(safe)
        dest = UPLOADS_DIR / f"{stem}_{int(datetime.utcnow().timestamp())}{suffix}"
    dest.write_bytes(data)
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO files (user_id, filename, original_name, size, content_type, path) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], dest.name, original, len(data), file.content_type or "", str(dest)),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM files WHERE id=?", (cur.lastrowid,)).fetchone()
        return row_to_dict(row)
    finally:
        _close(conn)


@app.get("/api/files")
def list_files(user=Depends(get_current_user)):
    conn = get_connection()
    try:
        return rows_to_dicts(conn.execute(
            "SELECT * FROM files WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall())
    finally:
        _close(conn)


@app.get("/api/files/{file_id}/download")
def download_file(file_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM files WHERE id=? AND user_id=?", (file_id, user["id"])).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="File not found")
        path = row["path"]
    finally:
        _close(conn)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File not found on disk")
    return FileResponse(path, filename=row["original_name"])


@app.delete("/api/files/{file_id}")
def delete_file(file_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM files WHERE id=? AND user_id=?", (file_id, user["id"])).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="File not found")
        conn.execute("DELETE FROM files WHERE id=?", (file_id,))
        conn.commit()
        path = row["path"]
    finally:
        _close(conn)
    try:
        if os.path.exists(path):
            os.remove(path)
    except Exception:
        pass
    return {"ok": True}


@app.post("/api/files/{file_id}/analyze")
def analyze_file(file_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM files WHERE id=? AND user_id=?", (file_id, user["id"])).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="File not found")
        path, original = row["path"], row["original_name"]
    finally:
        _close(conn)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File not found on disk")
    data = Path(path).read_bytes()
    if original.lower().endswith(".csv"):
        return analyze_csv(data)
    text = read_document(data, original)
    return {"summary": summarize_text(text, 3), "length": len(text)}


@app.post("/api/files/{file_id}/summarize")
def summarize_file(file_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM files WHERE id=? AND user_id=?", (file_id, user["id"])).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="File not found")
        path, original = row["path"], row["original_name"]
    finally:
        _close(conn)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File not found on disk")
    data = Path(path).read_bytes()
    text = read_document(data, original)
    return {"summary": summarize_text(text, 3), "length": len(text)}


# ---------- Reports ----------
@app.get("/api/reports")
def list_reports(user=Depends(get_current_user)):
    conn = get_connection()
    try:
        return rows_to_dicts(conn.execute(
            "SELECT * FROM reports WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall())
    finally:
        _close(conn)


@app.get("/api/reports/{report_id}/download")
def download_report(report_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM reports WHERE id=? AND user_id=?", (report_id, user["id"])).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Report not found")
        path = row["path"]
        title = row["title"]
    finally:
        _close(conn)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Report not found on disk")
    return FileResponse(path, filename=os.path.basename(path))


# ---------- Tools ----------
@app.post("/api/tools/calculator")
def calculator(payload: CalculatorRequest, user=Depends(get_current_user)):
    try:
        result = calculate(payload.expression)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"result": result, "expression": payload.expression}


@app.post("/api/tools/summarize")
def summarize(payload: SummarizeRequest, user=Depends(get_current_user)):
    return {"summary": summarize_text(payload.text, payload.max_sentences)}


@app.post("/api/tools/csv-analyze")
async def csv_analyze(file: UploadFile = File(...), user=Depends(get_current_user)):
    data = await file.read()
    try:
        return analyze_csv(data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
