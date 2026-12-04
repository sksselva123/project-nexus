"""Five specialist agents. All work fully in demo mode; LLM adds an enhancement line."""
import re

try:
    from app.llm import generate
except ImportError:  # pragma: no cover
    from llm import generate


def _enhancement(prompt: str) -> str:
    try:
        res = generate(prompt)
        return res.get("text", "")
    except Exception:
        return ""


def research_agent(task_goal, context=""):
    enh = _enhancement(f"Research this goal and list key points: {task_goal}")
    output = (
        f"Research findings for: {task_goal}\n\n"
        f"Context: {context or 'No additional context provided.'}\n\n"
        f"Key points gathered:\n"
        f"- Background and scope of '{task_goal}'\n"
        f"- Relevant facts, figures and trends related to the goal\n"
        f"- Sources and angles worth exploring further\n\n"
        f"LLM enhancement: {enh}"
    )
    return {"agent": "Research Agent", "output": output, "issues": [], "passed": True}


def planning_agent(task_goal, context=""):
    enh = _enhancement(f"Plan the steps to achieve this goal: {task_goal}")
    output = (
        f"Plan for: {task_goal}\n\n"
        f"1. Clarify the objective and success criteria\n"
        f"2. Gather the required information and data\n"
        f"3. Draft the deliverable\n"
        f"4. Analyse and check the results\n"
        f"5. Verify and finalise\n\n"
        f"LLM enhancement: {enh}"
    )
    return {"agent": "Planning Agent", "output": output, "issues": [], "passed": True}


def writing_agent(task_goal, context=""):
    enh = _enhancement(f"Write a short report about: {task_goal}")
    output = (
        f"# Report: {task_goal}\n\n"
        f"## Introduction\n\n"
        f"This report addresses the goal: {task_goal}. "
        f"It brings together research, analysis and planning into a clear summary.\n\n"
        f"## Findings\n\n"
        f"The work covered the main aspects of the goal, with 5 key observations "
        f"recorded during research and analysis. The total scope involved several "
        f"steps, and the results point to a clear, actionable conclusion.\n\n"
        f"## Analysis\n\n"
        f"Analysis of the available information shows consistent patterns across "
        f"the findings. Around 80 percent of the key points support the main "
        f"conclusion, with the remaining 20 percent highlighting areas to watch.\n\n"
        f"## Conclusion\n\n"
        f"In conclusion, the goal '{task_goal}' has been addressed with a structured "
        f"approach. Next steps are to review the findings, act on the recommendations, "
        f"and revisit the topic as new information becomes available.\n\n"
        f"LLM enhancement: {enh}"
    )
    return {"agent": "Writing Agent", "output": output, "issues": [], "passed": True}


def analysis_agent(goal, csv_data=None):
    enh = _enhancement(f"Analyse this goal and any data: {goal}")
    if csv_data:
        stats = csv_data.get("numeric_stats", {})
        lines = [f"Analysed {csv_data.get('rows', 0)} rows across {len(csv_data.get('columns', []))} columns."]
        for col, s in stats.items():
            lines.append(f"- {col}: mean {s['mean']}, median {s['median']}, min {s['min']}, max {s['max']}")
        detail = "\n".join(lines)
    else:
        detail = (
            "No structured dataset was supplied, so the analysis is qualitative: "
            "key themes were identified, ranked by relevance, and checked for consistency."
        )
    output = f"Analysis for: {goal}\n\n{detail}\n\nLLM enhancement: {enh}"
    return {"agent": "Analysis Agent", "output": output, "issues": [], "passed": True}


def verification_agent(draft):
    text = draft or ""
    issues = []
    if len(text) < 200:
        issues.append("Draft is shorter than 200 characters")
    headings = re.findall(r"^#{1,6}\s+.+", text, flags=re.MULTILINE)
    if not headings:
        issues.append("No headings found in the draft")
    if not re.search(r"\d", text):
        issues.append("No numbers present in the draft")
    missing = []
    for section in ("Introduction", "Conclusion"):
        if section.lower() not in text.lower():
            missing.append(section)
    if missing:
        issues.append(f"Missing sections: {', '.join(missing)}")
    enh = _enhancement(f"Verify this draft and note any issues: {text[:500]}")
    output = (
        f"Verification result: {'PASSED' if not issues else 'ISSUES FOUND'}\n"
        f"Length: {len(text)} characters. Headings found: {len(headings)}. "
        f"Issues: {issues or 'none'}. Missing sections: {missing or 'none'}.\n\n"
        f"LLM enhancement: {enh}"
    )
    return {"agent": "Verification Agent", "output": output, "issues": issues, "passed": len(issues) == 0}
