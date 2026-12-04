"""Idempotent seed: demo user, 5 agents, 3 completed sample tasks."""
import json

try:
    from app.auth import hash_password
except ImportError:  # pragma: no cover
    from auth import hash_password


AGENTS = [
    ("Research Agent", "Research", "Gathers sources, facts and background on any topic."),
    ("Planning Agent", "Planning", "Breaks a goal into an ordered, dependency-aware plan."),
    ("Writing Agent", "Writing", "Drafts clear, structured reports and summaries."),
    ("Analysis Agent", "Analysis", "Analyses data, computes statistics and finds patterns."),
    ("Verification Agent", "Verification", "Checks drafts for accuracy, completeness and structure."),
]


def seed_if_empty(conn):
    cur = conn.cursor()
    # Demo user
    row = cur.execute("SELECT id FROM users WHERE email = ?", ("demo@nexus.ai",)).fetchone()
    if row is None:
        cur.execute(
            "INSERT INTO users (email, name, password_hash) VALUES (?, ?, ?)",
            ("demo@nexus.ai", "Demo User", hash_password("Demo1234")),
        )
        demo_id = cur.lastrowid
    else:
        demo_id = row[0]

    # Agents
    for name, role, desc in AGENTS:
        cur.execute(
            "INSERT OR IGNORE INTO agents (name, role, description, status, tasks_completed) VALUES (?, ?, ?, 'idle', 0)",
            (name, role, desc),
        )

    # Sample tasks only if no tasks exist at all
    count = cur.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
    if count == 0:
        samples = [
            ("Research the future of renewable energy", "research", "completed", 100,
             "Completed research report on renewable energy trends."),
            ("Write a report on remote work trends", "report", "completed", 100,
             "Completed report on remote work trends."),
            ("Analyse quarterly sales data", "analysis", "completed", 100,
             "Completed analysis of quarterly sales data."),
        ]
        for goal, typ, status, progress, summary in samples:
            cur.execute(
                "INSERT INTO tasks (user_id, goal, type, status, progress, approval_required, result_summary) VALUES (?, ?, ?, ?, ?, 0, ?)",
                (demo_id, goal, typ, status, progress, summary),
            )
            task_id = cur.lastrowid
            steps = [
                ("Gather sources and research the topic", "Research Agent"),
                ("Plan the structure and key questions", "Planning Agent"),
                ("Draft the findings", "Writing Agent"),
                ("Analyse the findings and data", "Analysis Agent"),
                ("Verify facts and completeness", "Verification Agent"),
            ]
            for i, (title, agent) in enumerate(steps):
                cur.execute(
                    "INSERT INTO subtasks (task_id, title, agent, status, order_index, depends_on, result) VALUES (?, ?, ?, 'completed', ?, ?, ?)",
                    (task_id, title, agent, i, json.dumps([i - 1]) if i > 0 else json.dumps([]),
                     f"Completed: {title}"),
                )
            cur.execute(
                "INSERT INTO execution_logs (task_id, level, message) VALUES (?, 'info', ?)",
                (task_id, f"Task completed: {goal}"),
            )
            cur.execute(
                "UPDATE agents SET tasks_completed = tasks_completed + 1 WHERE name IN ('Research Agent','Planning Agent','Writing Agent','Analysis Agent','Verification Agent')"
            )
        cur.execute(
            "INSERT INTO memory (user_id, key, value) VALUES (?, 'preferred_format', 'markdown')",
            (demo_id,),
        )
        cur.execute(
            "INSERT INTO memory (user_id, key, value) VALUES (?, 'default_agent', 'Research Agent')",
            (demo_id,),
        )
        cur.execute(
            "INSERT INTO memory (user_id, key, value) VALUES (?, 'interests', 'renewable energy, remote work, sales data')",
            (demo_id,),
        )
    conn.commit()
