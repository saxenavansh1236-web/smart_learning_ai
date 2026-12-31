"""Feature routes: tutor, concept practice, plans, revision, careers, reports, model insights, teacher tools."""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from auth_utils import login_required, student_required, teacher_required
from database import get_db, now_str
from security import audit, clean_text, clean_topic
from modules.analytics import student_summary, early_warning
from modules.predictor import predict, model_report
from modules.reports import full_profile, summary_text
from modules.planner import study_plan, topic_study_plan, learning_path, rule_careers
from modules.spaced import due_questions, pending_questions, due_count
from modules.tutor import chat as tutor_chat, history as chat_history, clear_history, suggestions, LANGUAGES
from modules.ai_client import ask_ai
from modules.generator import GeneratorError, generate_for_concept
from modules.gap_detection import (missed_concepts, topic_accuracy, class_accuracy, class_weak_concepts, detect_weak_topics,
                                   repeated_mistakes)
from modules.interventions import student_actions, class_actions

bp = Blueprint("features", __name__)


# ---------- concept practice (separate practice for one weak concept) ----------
def _start_concept_practice(uid, topic, concept):
    """Build a practice quiz: questions of the concept first (mistakes first), then topic questions."""
    def concept_ids():
        db = get_db()
        rows = db.execute("""SELECT q.id, (SELECT COUNT(*) FROM attempts a WHERE a.user_id = ? AND a.question_id = q.id
                                           AND a.is_correct = 0) AS w
                             FROM questions q WHERE q.topic = ? AND q.subtopic = ? ORDER BY w DESC, RANDOM()""",
                          (uid, topic, concept)).fetchall()
        db.close()
        return [r["id"] for r in rows]

    ids = concept_ids()
    if not ids:
        flash("That concept was not found.", "danger")
        return redirect(url_for("features.path"))
    if len(ids) < 5:                                   # too few questions: ask the AI for extra ones (optional)
        try:
            generate_for_concept(topic, concept, 6)
            ids = concept_ids()
        except GeneratorError:
            flash("Using the questions already stored for this concept (AI extra questions are not available now).", "info")
    ids = ids[:8]
    db = get_db()
    marks = ",".join("?" * len(ids))
    fillers = [r["id"] for r in db.execute(
        f"SELECT id FROM questions WHERE topic = ? AND id NOT IN ({marks}) ORDER BY RANDOM()", (topic, *ids))]
    cur = db.execute("INSERT INTO quiz_sessions (user_id, topic, date) VALUES (?,?,?)",
                     (uid, f"Practice: {concept}", now_str()))
    db.commit()
    db.close()
    queue = ids + fillers[:max(0, 8 - len(ids))]
    session["quiz"] = {"sid": cur.lastrowid, "topic": f"Practice: {concept}", "length": len(queue), "asked": [],
                       "score": 0, "current_qid": None, "started": 0, "ability": 0.5, "last_concept": None,
                       "reason": "", "queue": queue}
    return redirect(url_for("quiz"))


@bp.route("/concept/practice", methods=["POST"])
@student_required
def concept_practice():
    topic, concept = clean_topic(request.form.get("topic", "")), clean_topic(request.form.get("concept", ""))
    if not topic or not concept:
        flash("Invalid concept.", "danger")
        return redirect(url_for("features.path"))
    return _start_concept_practice(session["user_id"], topic, concept)


@bp.route("/tutor/practice", methods=["POST"])
@student_required
def tutor_practice():
    """Practice questions generated from the student's own mistakes."""
    uid = session["user_id"]
    target = (repeated_mistakes(uid) or detect_weak_topics(uid) or missed_concepts(uid) or [None])[0]
    if not target:
        flash("No mistakes to practise yet. Take a quiz first.", "info")
        return redirect(url_for("features.chat"))
    return _start_concept_practice(uid, target["main_topic"], target["topic"])


# ---------- context-aware AI tutor (multilingual + voice in the page) ----------
@bp.route("/chat", methods=["GET", "POST"])
@student_required
def chat():
    uid = session["user_id"]
    if request.method == "POST":
        message = clean_text(request.form.get("message", ""), 500)
        language = request.form.get("language", "English")
        language = language if language in LANGUAGES else "English"
        session["chat_lang"] = language
        if message:
            try:
                tutor_chat(uid, message, language)
            except GeneratorError as e:
                flash(f"Tutor is unavailable right now: {e}", "danger")
        return redirect(url_for("features.chat"))
    q = clean_text(request.args.get("q", ""), 300)
    prefill = f"Explain this question simply and why the correct answer is right: {q}" if q else ""
    return render_template("chat.html", messages=chat_history(uid, 30), languages=LANGUAGES,
                           lang=session.get("chat_lang", "English"), prefill=prefill, tips=suggestions(uid))


@bp.route("/chat/clear", methods=["POST"])
@student_required
def chat_clear():
    clear_history(session["user_id"])
    return redirect(url_for("features.chat"))


# ---------- smart study plan (searched topic OR weak quiz concepts) ----------
@bp.route("/plan", methods=["GET", "POST"])
@student_required
def plan():
    days, hours = 7, 2.0
    topic = ""
    use_ai = True
    extra_topics = []
    if request.method == "POST":
        raw_topic = request.form.get("topic", "").strip()
        if raw_topic:
            cleaned = clean_topic(raw_topic)
            if not cleaned:
                flash("Enter a valid topic (2-60 letters, numbers or simple symbols).", "warning")
                raw_topic = ""
            else:
                topic = cleaned
        use_ai = request.form.get("use_ai") == "1"
        try:
            days = max(1, min(60, int(request.form.get("days", 7))))
            hours = max(0.5, min(8.0, float(request.form.get("hours", 2))))
        except ValueError:
            flash("Please enter valid numbers.", "danger")
    else:
        raw_q = request.args.get("topic", "").strip()
        if raw_q:
            topic = clean_topic(raw_q) or ""
        extra_topics = [c for c in (clean_topic(x) for x in request.args.getlist("t")) if c][:10]
        if extra_topics and not topic:
            topic = "Roadmap Stage Topics"

    if topic or extra_topics:
        built = topic_study_plan(topic, days, hours, extra_topics=extra_topics, use_ai=use_ai)
    else:
        built = study_plan(session["user_id"], days, hours)
    return render_template(
        "plan.html",
        plan=built,
        days=days,
        hours=hours,
        topic=topic,
        use_ai=use_ai,
        quick_topics=["Cybersecurity", "Web Development", "Data Science", "Python", "SQL", "Operating Systems"],
    )


# ---------- learning path: concept mastery + a practice plan per weak concept ----------
@bp.route("/path")
@student_required
def path():
    return render_template("path.html", data=learning_path(session["user_id"]))


# ---------- revision with spaced repetition ----------
@bp.route("/revision")
@student_required
def revision():
    uid = session["user_id"]
    return render_template("revision.html", pending=pending_questions(uid), due=due_count(uid))


@bp.route("/revision/start", methods=["POST"])
@student_required
def revision_start():
    uid = session["user_id"]
    questions = pending_questions(uid, 10) if request.form.get("all") else due_questions(uid, 10)
    if not questions:
        flash("Nothing to revise right now. Wrong answers from your quizzes appear here.", "info")
        return redirect(url_for("features.revision"))
    ids = [q["id"] for q in questions]
    db = get_db()
    cur = db.execute("INSERT INTO quiz_sessions (user_id, topic, date) VALUES (?,?,?)", (uid, "Spaced Revision", now_str()))
    db.commit()
    db.close()
    session["quiz"] = {"sid": cur.lastrowid, "topic": "Spaced Revision", "length": len(ids), "asked": [], "score": 0,
                       "current_qid": None, "started": 0, "ability": 0.5, "last_concept": None, "reason": "", "queue": ids}
    return redirect(url_for("quiz"))


# ---------- career and skill recommendations ----------
@bp.route("/careers", methods=["GET", "POST"])
@student_required
def careers():
    acc = sorted([t for t in topic_accuracy(session["user_id"]) if t["status"] != "new"], key=lambda t: -t["accuracy"])
    strong = [t for t in acc if t["accuracy"] >= 60] or acc
    ai_text = None
    if request.method == "POST":
        weak = [t["topic"] for t in acc if t["status"] == "weak"]
        prompt = ("A student has these strong areas: " + (", ".join(t["topic"] for t in strong[:6]) or "none yet")
                  + ". Weak areas: " + (", ".join(weak[:6]) or "none") + ". Suggest 3 suitable career paths "
                  "and 5 skills to learn next. Use short plain text with simple bullet points.")
        try:
            ai_text = ask_ai(prompt)
        except GeneratorError as e:
            flash(f"AI suggestions are unavailable right now: {e}", "danger")
    return render_template("careers.html", careers=rule_careers([t["topic"] for t in strong]), strong=strong[:6], ai_text=ai_text)


# ---------- explainable report (also the parent report) ----------
@bp.route("/report")
@student_required
def report():
    p = full_profile(session["user_id"])
    return render_template("report.html", p=p, name=session["name"], teacher=False, actions=None,
                           summary=summary_text(session["name"], p))


# ---------- model insights ----------
@bp.route("/model")
@login_required
def model():
    return render_template("model.html", report=model_report())


# ---------- teacher tools ----------
RISK_ORDER = {"High": 0, "Medium": 1, "Low": 2}


@bp.route("/teacher")
@teacher_required
def teacher():
    db = get_db()
    students = db.execute("SELECT id, name, email FROM users WHERE role = 'student' ORDER BY name").fetchall()
    db.close()
    rows = []
    for st in students:
        s = student_summary(st["id"])
        pred = predict(s)
        acts = student_actions(s, pred, detect_weak_topics(st["id"]), repeated_mistakes(st["id"]))
        rows.append({"id": st["id"], "name": st["name"], "email": st["email"], "s": s, "pred": pred,
                     "warn": early_warning(s, pred), "actions": acts})
    rows.sort(key=lambda r: (RISK_ORDER.get(r["warn"]["level"], 3), r["name"]))
    gaps = class_accuracy()
    weak_concepts = class_weak_concepts()
    return render_template("teacher.html", rows=rows, gaps=gaps, weak_concepts=[c for c in weak_concepts if c["weak"]][:6],
                           class_acts=class_actions(weak_concepts, rows),
                           high=sum(1 for r in rows if r["warn"]["level"] == "High"))


@bp.route("/teacher/attendance", methods=["POST"])
@teacher_required
def teacher_attendance():
    try:
        uid = int(request.form["user_id"])
        value = float(request.form["attendance"])
        if not 0 <= value <= 100:
            raise ValueError
    except (KeyError, ValueError):
        flash("Enter attendance as a number from 0 to 100.", "danger")
        return redirect(url_for("features.teacher"))
    db = get_db()
    st = db.execute("SELECT name, attendance, attendance_set FROM users WHERE id = ? AND role = 'student'", (uid,)).fetchone()
    if not st:
        db.close()
        flash("Student not found.", "danger")
        return redirect(url_for("features.teacher"))
    db.execute("UPDATE users SET attendance = ?, attendance_set = 1 WHERE id = ?", (value, uid))
    db.commit()
    db.close()
    old = f"{st['attendance']:.0f}" if st["attendance_set"] and st["attendance"] is not None else "not set"
    audit("attendance_update", f"{st['name']} (id {uid}): {old} -> {value:.0f}")
    flash("Attendance updated.", "success")
    return redirect(url_for("features.teacher"))


@bp.route("/teacher/student/<int:uid>")
@teacher_required
def teacher_student(uid):
    db = get_db()
    st = db.execute("SELECT name FROM users WHERE id = ? AND role = 'student'", (uid,)).fetchone()
    db.close()
    if not st:
        flash("Student not found.", "danger")
        return redirect(url_for("features.teacher"))
    audit("view_student_report", f"{st['name']} (id {uid})")
    p = full_profile(uid)
    acts = student_actions(p["s"], p["pred"], p["weak"], p["repeated"])
    return render_template("report.html", p=p, name=st["name"], teacher=True, actions=acts,
                           summary=summary_text(st["name"], p))


@bp.route("/teacher/audit")
@teacher_required
def teacher_audit():
    db = get_db()
    rows = db.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT 200").fetchall()
    db.close()
    return render_template("audit.html", rows=rows)