import os
import sys
import tempfile

# Use a temp file DB before importing the app
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["NEXUS_DB_PATH"] = _tmp.name

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient  # noqa: E402

from app.database import init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed_if_empty  # noqa: E402
from app.database import get_connection  # noqa: E402

init_db()
_conn = get_connection()
seed_if_empty(_conn)
if os.environ.get("NEXUS_DB_PATH") != ":memory:":
    _conn.close()

client = TestClient(app)


def _auth_headers():
    r = client.post("/api/auth/register", json={
        "email": "test@nexus.ai", "name": "Test User", "password": "Test1234"})
    assert r.status_code in (201, 400), r.text
    if r.status_code == 201:
        token = r.json()["token"]
    else:
        r = client.post("/api/auth/login", json={
            "email": "test@nexus.ai", "password": "Test1234"})
        assert r.status_code == 200, r.text
        token = r.json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["mode"] in ("demo", "ollama")
    assert r.json()["db"] == "ok"


def test_register_login_me():
    headers = _auth_headers()
    r = client.get("/api/auth/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["email"] == "test@nexus.ai"


def test_unauth_401():
    r = client.get("/api/tasks")
    assert r.status_code == 401
    r = client.get("/api/dashboard/stats")
    assert r.status_code == 401


def test_create_task_planning():
    headers = _auth_headers()
    r = client.post("/api/tasks", json={"goal": "Research the future of renewable energy"},
                    headers=headers)
    assert r.status_code == 201, r.text
    data = r.json()
    assert data["goal"] == "Research the future of renewable energy"
    assert data["type"] == "research"
    assert len(data["subtasks"]) >= 4


def test_run_task_completes():
    headers = _auth_headers()
    r = client.post("/api/tasks", json={"goal": "Research solar power trends"},
                    headers=headers)
    task_id = r.json()["id"]
    r = client.post(f"/api/tasks/{task_id}/run", headers=headers)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["status"] == "completed", data
    assert data["progress"] == 100
    assert len(data.get("reports", [])) >= 1


def test_calculator():
    headers = _auth_headers()
    r = client.post("/api/tools/calculator", json={"expression": "2+3*4"}, headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["result"] == 14


def test_summarize():
    headers = _auth_headers()
    text = ("Cats are small domestic animals. They are known for their independence. "
            "Dogs are loyal companions. They enjoy walks and play. "
            "Birds can fly and sing beautiful songs.")
    r = client.post("/api/tools/summarize", json={"text": text, "max_sentences": 2},
                    headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["summary"]
    assert len(r.json()["summary"]) > 0


def test_csv_analyze():
    headers = _auth_headers()
    csv_bytes = b"product,sales\nA,10\nB,20\nC,30\n"
    r = client.post("/api/tools/csv-analyze", files={"file": ("test.csv", csv_bytes, "text/csv")},
                    headers=headers)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["rows"] == 3
    assert data["numeric_stats"]["sales"]["mean"] == 20


def test_dashboard_stats_real():
    headers = _auth_headers()
    r = client.get("/api/dashboard/stats", headers=headers)
    assert r.status_code == 200, r.text
    data = r.json()
    assert "total_tasks" in data
    assert data["total_tasks"] >= 1
    assert "tasks_by_status" in data
    assert "tasks_by_agent" in data
    assert "daily_tasks" in data
    assert len(data["daily_tasks"]) == 7
    assert "recent_activity" in data


def test_report_download():
    headers = _auth_headers()
    r = client.post("/api/tasks", json={"goal": "Research wind energy adoption"},
                    headers=headers)
    task_id = r.json()["id"]
    client.post(f"/api/tasks/{task_id}/run", headers=headers)
    r = client.get("/api/reports", headers=headers)
    assert r.status_code == 200, r.text
    assert len(r.json()) >= 1
    report_id = r.json()[0]["id"]
    r = client.get(f"/api/reports/{report_id}/download", headers=headers)
    assert r.status_code == 200, r.text
    assert len(r.content) > 0
