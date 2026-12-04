# PROJECT NEXUS — Architecture & Database Design

## System architecture

```mermaid
flowchart TB
    User([User / Browser]) --> FE[React + Vite + Tailwind<br/>Dashboard, Command Center,<br/>Tasks, Agents, Files]
    FE -->|fetch, JWT Bearer| API[FastAPI backend<br/>app/main.py]
    API --> Auth[Auth<br/>PBKDF2 + JWT]
    API --> Planner[Planner<br/>classify + split into subtasks]
    API --> Orch[Orchestrator<br/>dependency order, logs, progress]
    Orch --> R[Research Agent]
    Orch --> P[Planning Agent]
    Orch --> W[Writing Agent]
    Orch --> A[Analysis Agent]
    Orch --> V[Verification Agent]
    R & P & W & A & V --> LLM[LLM layer<br/>Ollama llama3.2<br/>or DEMO MODE fallback]
    R & P & W & A & V --> Tools[Tools<br/>calculator, summariser,<br/>CSV analyser, doc/PDF reader]
    API --> Out[Output Generator<br/>PDF / TXT / MD / CSV]
    API --> DB[(SQLite<br/>nexus.db)]
    API --> FS[Files<br/>backend/uploads/<br/>backend/outputs/]
    API --> Appr[Approval Gate<br/>sensitive goals pause<br/>until approve / reject]
```

### Request flow for one goal

```mermaid
sequenceDiagram
    participant U as User
    participant FE as Frontend
    participant API as FastAPI
    participant PL as Planner
    participant OR as Orchestrator
    participant AG as Agents + Tools
    participant DB as SQLite
    U->>FE: Enter goal (natural language)
    FE->>API: POST /api/tasks {goal}
    API->>PL: classify goal, build 4-7 subtasks
    PL-->>API: plan (agent, order, dependencies)
    API->>DB: insert task + subtasks
    FE->>API: POST /api/tasks/{id}/run
    API->>OR: run subtasks in dependency order
    OR->>AG: Research → Planning → Writing → Analysis → Verification
    AG-->>OR: outputs + logs
    OR->>DB: logs, progress %, status
    alt sensitive goal
        OR-->>FE: awaiting_approval (paused)
        U->>FE: Approve
        FE->>API: POST /api/tasks/{id}/approve
        API->>OR: resume to completion
    end
    OR->>API: generate PDF / TXT / MD reports
    API->>DB: reports, status=completed
    FE->>U: progress, logs, downloadable reports
```

## Database — ER diagram

```mermaid
erDiagram
    users ||--o{ tasks : creates
    users ||--o{ memory : owns
    users ||--o{ files : uploads
    users ||--o{ reports : owns
    users ||--o{ approvals : decides
    tasks ||--o{ subtasks : has
    tasks ||--o{ execution_logs : logs
    tasks ||--o{ executions : runs
    tasks ||--o{ reports : produces
    tasks ||--o{ approvals : requires
    agents ||--o{ subtasks : assigned_to

    users {
        int id PK
        string email UK
        string name
        string password_hash
        string created_at
    }
    tasks {
        int id PK
        int user_id FK
        string goal
        string type
        string status
        int progress
        int approval_required
        string approval_status
        string result_summary
        string created_at
        string updated_at
    }
    subtasks {
        int id PK
        int task_id FK
        string title
        string agent
        string status
        int order_index
        string depends_on
        string result
        string created_at
    }
    agents {
        int id PK
        string name UK
        string role
        string description
        string status
        int tasks_completed
    }
    executions {
        int id PK
        int task_id FK
        string agent
        string action
        string status
        string created_at
    }
    execution_logs {
        int id PK
        int task_id FK
        string level
        string message
        string created_at
    }
    memory {
        int id PK
        int user_id FK
        string key
        string value
        string created_at
    }
    files {
        int id PK
        int user_id FK
        string filename
        string original_name
        int size
        string content_type
        string path
        string created_at
    }
    reports {
        int id PK
        int task_id FK
        int user_id FK
        string title
        string format
        string path
        string created_at
    }
    approvals {
        int id PK
        int task_id FK
        int user_id FK
        string reason
        string status
        string created_at
        string decided_at
    }
```

## API table

See `README.md` for the full endpoint table. All endpoints are under `/api`.
Protected routes require `Authorization: Bearer <JWT>`.

## Module map (backend)

| File | Responsibility |
|---|---|
| `app/main.py` | FastAPI app, all routes, orchestrator, approval gate |
| `app/database.py` | SQLite connection, schema (10 tables) |
| `app/auth.py` | PBKDF2 hashing, JWT create/verify, current-user dependency |
| `app/planner.py` | Goal classification, 4–7 subtask plans with dependencies |
| `app/agents.py` | 5 agent functions (research / planning / writing / analysis / verification) |
| `app/tools.py` | Safe calculator, summariser, CSV analyser, doc/PDF reader |
| `app/llm.py` | Ollama client (5 s timeout) + labelled demo fallback |
| `app/outputs.py` | Markdown/TXT/CSV/PDF report writer (reportlab or pure-Python PDF) |
| `app/seed.py` | Demo user, 5 agents, 3 sample tasks, memory entries |
| `app/schemas.py` | Pydantic request validation |
