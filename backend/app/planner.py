"""Goal classification + task planning."""


def classify_goal(goal: str) -> str:
    g = (goal or "").lower()
    if any(k in g for k in ("research", "explore", "investigate")):
        return "research"
    if any(k in g for k in ("report", "document", "write")):
        return "report"
    if any(k in g for k in ("analyse", "analyze", "dataset", "csv", "data")):
        return "analysis"
    if "summariz" in g:
        return "summarize"
    if any(k in g for k in ("presentation", "slides", "outline")):
        return "presentation"
    if any(k in g for k in ("calculat", "math")):
        return "calculation"
    return "general"


def _plan(title_agent_pairs):
    out = []
    for i, (title, agent) in enumerate(title_agent_pairs):
        depends = [i - 1] if i > 0 else []
        out.append({"title": title, "agent": agent, "order_index": i, "depends_on": depends})
    return out


def plan_tasks(goal: str, task_type: str = None) -> list:
    t = task_type or classify_goal(goal)
    if t == "research":
        return _plan([
            ("Gather sources and research the topic", "Research Agent"),
            ("Plan the structure and key questions", "Planning Agent"),
            ("Draft the research findings", "Writing Agent"),
            ("Analyse the findings and data", "Analysis Agent"),
            ("Verify facts, sources and completeness", "Verification Agent"),
        ])
    if t == "report":
        return _plan([
            ("Research the report topic", "Research Agent"),
            ("Plan the report structure", "Planning Agent"),
            ("Draft the report", "Writing Agent"),
            ("Analyse supporting data", "Analysis Agent"),
            ("Verify the report for accuracy and completeness", "Verification Agent"),
        ])
    if t == "analysis":
        return _plan([
            ("Gather and inspect the dataset", "Research Agent"),
            ("Plan the analysis approach", "Planning Agent"),
            ("Analyse the data and compute statistics", "Analysis Agent"),
            ("Draft the analysis findings", "Writing Agent"),
            ("Verify calculations and conclusions", "Verification Agent"),
        ])
    if t == "summarize":
        return _plan([
            ("Read and gather the source material", "Research Agent"),
            ("Plan the summary structure", "Planning Agent"),
            ("Draft the summary", "Writing Agent"),
            ("Verify the summary against the source", "Verification Agent"),
        ])
    if t == "presentation":
        return _plan([
            ("Research the presentation topic", "Research Agent"),
            ("Plan the outline and slide structure", "Planning Agent"),
            ("Draft the slide content", "Writing Agent"),
            ("Analyse supporting points and data", "Analysis Agent"),
            ("Verify the presentation for completeness", "Verification Agent"),
        ])
    if t == "calculation":
        return _plan([
            ("Gather the numbers and requirements", "Research Agent"),
            ("Plan the calculation steps", "Planning Agent"),
            ("Perform the calculation", "Analysis Agent"),
            ("Draft the calculation explanation", "Writing Agent"),
            ("Verify the result", "Verification Agent"),
        ])
    # general
    return _plan([
        ("Understand the goal and gather context", "Research Agent"),
        ("Plan the approach", "Planning Agent"),
        ("Draft the output", "Writing Agent"),
        ("Analyse the results", "Analysis Agent"),
        ("Verify the output", "Verification Agent"),
    ])
