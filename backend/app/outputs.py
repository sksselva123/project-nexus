"""Report outputs: md / txt / csv / pdf (reportlab if present, else pure-python PDF)."""
import csv
import io
import os
import re
from pathlib import Path

_BASE_DIR = Path(__file__).resolve().parent.parent  # backend/
# On Vercel serverless only /tmp is writable; set NEXUS_OUTPUTS_DIR=/tmp/nexus-outputs there.
OUTPUTS_DIR = Path(os.environ.get("NEXUS_OUTPUTS_DIR") or (_BASE_DIR / "outputs"))


def _safe_name(title: str) -> str:
    name = re.sub(r"[^A-Za-z0-9_-]+", "_", (title or "report").strip())[:60]
    return name or "report"


def _minimal_pdf_bytes(text: str) -> bytes:
    # Minimal valid PDF with text lines (Helvetica, one page per ~45 lines).
    lines = []
    for raw in text.splitlines():
        # Escape PDF string chars and wrap roughly
        line = raw.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        while len(line) > 95:
            lines.append(line[:95])
            line = line[95:]
        lines.append(line)
    if not lines:
        lines = [""]
    pages = [lines[i:i + 45] for i in range(0, len(lines), 45)] or [[""]]
    objects = []
    # 1: Catalog, 2: Pages, then per-page: Page + Contents
    page_ids = []
    content_ids = []
    next_id = 3
    for _ in pages:
        page_ids.append(next_id)
        content_ids.append(next_id + 1)
        next_id += 2
    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects.append((1, "<< /Type /Catalog /Pages 2 0 R >>"))
    objects.append((2, f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>"))
    for pid, cid, page_lines in zip(page_ids, content_ids, pages):
        objects.append((pid, f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 100 0 R >> >> /Contents {cid} 0 R >>"))
        stream_lines = ["BT /F1 11 Tf 50 750 Td"]
        for i, ln in enumerate(page_lines):
            if i:
                stream_lines.append("0 -16 Td")
            stream_lines.append(f"({ln}) Tj")
        stream_lines.append("ET")
        stream = "\n".join(stream_lines)
        objects.append((cid, f"<< /Length {len(stream.encode('utf-8'))} >>\nstream\n{stream}\nendstream"))
    font_id = next_id
    objects.append((font_id, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"))
    # Renumber: font object id is 100 in page refs — use actual font_id instead.
    # Fix page objects to reference font_id.
    fixed = []
    for oid, body in objects:
        fixed.append((oid, body.replace("100 0 R", f"{font_id} 0 R")))
    objects = fixed
    out = bytearray(b"%PDF-1.4\n")
    offsets = {}
    for oid, body in sorted(objects):
        offsets[oid] = len(out)
        out += f"{oid} 0 obj\n{body}\nendobj\n".encode("utf-8")
    xref_pos = len(out)
    max_id = max(oid for oid, _ in objects)
    out += f"xref\n0 {max_id + 1}\n".encode("utf-8")
    out += b"0000000000 65535 f \n"
    for i in range(1, max_id + 1):
        off = offsets.get(i, 0)
        out += f"{off:010d} 00000 n \n".encode("utf-8")
    out += f"trailer\n<< /Size {max_id + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("utf-8")
    return bytes(out)


def save_report(task_id, user_id, title, markdown, format="md"):
    """Write a report file to backend/outputs/ and return (path, filename)."""
    fmt = (format or "md").lower().lstrip(".")
    if fmt not in ("md", "txt", "csv", "pdf"):
        fmt = "md"
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    base = f"task_{task_id}_{_safe_name(title)}"
    filename = f"{base}.{fmt}"
    path = OUTPUTS_DIR / filename
    if fmt == "pdf":
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

            doc = SimpleDocTemplate(str(path), pagesize=A4)
            styles = getSampleStyleSheet()
            story = []
            for line in markdown.splitlines():
                if not line.strip():
                    story.append(Spacer(1, 6))
                    continue
                # Escape XML-ish chars for Paragraph
                safe = (
                    line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                )
                if line.startswith("# "):
                    story.append(Paragraph(safe[2:], styles["Title"]))
                elif line.startswith("## "):
                    story.append(Paragraph(safe[3:], styles["Heading2"]))
                elif line.startswith("### "):
                    story.append(Paragraph(safe[4:], styles["Heading3"]))
                else:
                    story.append(Paragraph(safe, styles["Normal"]))
            doc.build(story)
        except Exception:
            path.write_bytes(_minimal_pdf_bytes(markdown))
    elif fmt == "csv":
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["section", "content"])
            for line in markdown.splitlines():
                w.writerow(["", line])
    elif fmt == "txt":
        # Strip markdown heading markers for plain text
        txt = re.sub(r"^#{1,6}\s+", "", markdown, flags=re.MULTILINE)
        path.write_text(txt, encoding="utf-8")
    else:
        path.write_text(markdown, encoding="utf-8")
    return str(path), filename
