"""Tools: safe calculator, extractive summarizer, CSV analysis, document reading, report markdown."""
import ast
import csv
import io
import math
import re
import statistics
from collections import Counter


# ---------- Calculator (safe, AST only) ----------
_ALLOWED_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod)
_ALLOWED_UNARYOPS = (ast.UAdd, ast.USub)


def calculate(expression: str):
    if not isinstance(expression, str) or not expression.strip():
        raise ValueError("Expression must be a non-empty string")
    expr = expression.strip()
    # Reject anything that is not numbers/operators/parens/whitespace/dot
    if not re.fullmatch(r"[0-9\s\+\-\*/\%\(\)\.\^]+", expr):
        raise ValueError("Invalid characters in expression. Only numbers and + - * / ** % ( ) are allowed.")
    # Allow ^ as alias for **? No — keep strict: reject ^ to avoid ambiguity.
    if "^" in expr:
        raise ValueError("Use ** for exponentiation, not ^.")
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as e:
        raise ValueError(f"Invalid expression: {e}")

    def _eval(node):
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                return node.value
            raise ValueError("Only numbers are allowed")
        if isinstance(node, ast.Num):  # py <3.8 compat
            return node.n
        if isinstance(node, ast.BinOp) and isinstance(node.op, _ALLOWED_BINOPS):
            left = _eval(node.left)
            right = _eval(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            if isinstance(node.op, ast.Pow):
                return left ** right
            if isinstance(node.op, ast.Mod):
                return left % right
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, _ALLOWED_UNARYOPS):
            val = _eval(node.operand)
            return +val if isinstance(node.op, ast.UAdd) else -val
        raise ValueError("Unsupported expression element: only + - * / ** % and parentheses are allowed")

    result = _eval(tree)
    if isinstance(result, float) and (math.isinf(result) or math.isnan(result)):
        raise ValueError("Result is not a finite number")
    return result


# ---------- Summarizer (extractive, word-frequency) ----------
_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")
_WORD = re.compile(r"[a-z0-9]+")


def summarize_text(text: str, max_sentences: int = 3) -> str:
    if not text or not text.strip():
        return ""
    sentences = [s.strip() for s in _SENT_SPLIT.split(text.strip()) if s.strip()]
    if len(sentences) <= max_sentences:
        return " ".join(sentences)
    words = _WORD.findall(text.lower())
    freq = Counter(words)
    # Simple stopword set
    stop = {"the", "a", "an", "and", "or", "of", "to", "in", "is", "are", "was", "were",
            "for", "on", "with", "as", "by", "at", "it", "this", "that", "from", "be", "has", "have"}
    scored = []
    for i, s in enumerate(sentences):
        ws = _WORD.findall(s.lower())
        score = sum(freq.get(w, 0) for w in ws if w not in stop)
        # Slight preference for earlier sentences
        scored.append((score, -i, i, s))
    scored.sort(reverse=True)
    top = sorted(scored[:max_sentences], key=lambda x: x[2])
    return " ".join(s for _, _, _, s in top)


# ---------- CSV analysis ----------
def _is_number(v):
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False


def analyze_csv(file_bytes: bytes) -> dict:
    try:
        text = file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = file_bytes.decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise ValueError("CSV file is empty or has no header row")
    columns = [c for c in reader.fieldnames if c is not None]
    rows = list(reader)
    numeric_stats = {}
    missing = {c: 0 for c in columns}
    for c in columns:
        vals = []
        for r in rows:
            v = r.get(c)
            if v is None or str(v).strip() == "":
                missing[c] += 1
            elif _is_number(v):
                vals.append(float(v))
        if vals:
            numeric_stats[c] = {
                "count": len(vals),
                "mean": round(statistics.mean(vals), 4),
                "median": round(statistics.median(vals), 4),
                "min": min(vals),
                "max": max(vals),
            }
    return {
        "rows": len(rows),
        "columns": columns,
        "numeric_stats": numeric_stats,
        "missing_counts": missing,
        "preview": rows[:5],
    }


# ---------- Document reading ----------
def read_document(data: bytes, filename: str) -> str:
    name = (filename or "").lower()
    if name.endswith((".txt", ".md", ".markdown")):
        return data.decode("utf-8", errors="replace")
    if name.endswith(".csv"):
        return data.decode("utf-8", errors="replace")
    if name.endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except ImportError as e:
            raise ValueError("PDF reading requires pypdf, which is not installed") from e
        try:
            reader = PdfReader(io.BytesIO(data))
            parts = []
            for page in reader.pages:
                parts.append(page.extract_text() or "")
            return "\n".join(parts)
        except Exception as e:
            raise ValueError(f"Could not read PDF: {e}") from e
    # Fallback: try text decode
    return data.decode("utf-8", errors="replace")


def generate_report_markdown(task_goal: str, sections: dict) -> str:
    lines = [f"# Report: {task_goal}", ""]
    for title, body in sections.items():
        lines.append(f"## {title}")
        lines.append("")
        lines.append(str(body))
        lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("*Generated by PROJECT NEXUS — Autonomous AI Agent Platform*")
    return "\n".join(lines)
