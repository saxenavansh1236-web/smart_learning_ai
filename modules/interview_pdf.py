"""Builds the mock interview report as a PDF (needs: pip install reportlab)."""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer


def _safe(value):
    """The built-in PDF font covers Latin text only; escape markup and keep line breaks."""
    text = str(value or "").replace("✓", "yes").replace("✗ ", "").replace("\r", "")
    text = text.encode("cp1252", "replace").decode("cp1252")
    return escape(text).replace("\n", "<br/>")


def build_pdf(r, name):
    iv = r["interview"]
    styles = getSampleStyleSheet()
    story = []

    def add(text, style="BodyText"):
        story.append(Paragraph(text, styles[style]))

    def field(label, value):
        if value:
            add(f"<b>{label}:</b> {_safe(value)}")

    voice = [t["wpm"] for t in r["turns"] if t["answer_mode"] == "voice" and t["wpm"]]
    add("Mock Interview Report", "Title")
    field("Candidate", name)
    field("Role", iv["role"])
    field("Date", (iv["created"] or "")[:10])
    field("Overall score", f"{round(iv['overall_score'] or 0)}% - {iv['verdict'] or 'In progress'}")
    field("Rubric (out of 10)", f"Content {r['avg_content']}, Communication {r['avg_comm']}, Clarity {r['avg_clarity']}")
    field("Answered", f"{r['answered_count']} ({r['followups_count']} follow-up)")
    field("Words / fillers", f"{r['total_words']} / {r['total_fillers']}")
    field("Speaking speed", f"{round(sum(voice) / len(voice))} WPM" if voice else "No voice answers")

    add("Skill gap analysis", "Heading2")
    for label, pct in r.get("skills", []):
        field(label, f"{pct}%" if pct is not None else "Not enough data")

    for title, items in (("Top strengths", r["strengths"]), ("What to improve", r["improvements"])):
        if items:
            add(title, "Heading2")
            for item in items:
                add("- " + _safe(item))

    add("Question by question", "Heading2")
    for t in r["turns"]:
        if not t["answered_at"]:
            continue
        add(f"Q{t['pos']}. {_safe(t['question'])}", "Heading3")
        field("Score", f"{round(t['score_overall'] or 0)}%")
        field("Your answer", t["answer"])
        field("Feedback", t["feedback"])
        field("How to improve", t["improvements"])
        field("Improved answer", t["better_answer"])
        story.append(Spacer(1, 8))

    buffer = BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, title=f"Interview Report - {iv['role']}").build(story)
    buffer.seek(0)
    return buffer