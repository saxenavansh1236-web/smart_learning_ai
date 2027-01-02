"""Main Flask application: authentication, dashboard, adaptive quiz and learning growth."""
import hmac
import random
import time

from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.exceptions import HTTPException
from werkzeug.security import generate_password_hash, check_password_hash

import config
from auth_utils import student_required, login_required, current_user
from database import get_db, init_db, now_str
from features import bp as features_bp
from interview_routes import bp as interview_bp
from mock_interview_routes import bp as mock_interview_bp
from growth_routes import bp as growth_bp
from modules.topic_map import bp as topic_map_bp
from modules.study_tools import bp as study_tools_bp
from security import (init_security, audit, login_lock_minutes, record_login, valid_email, valid_name,
                      password_problem, clean_topic, clean_text)
from modules.quiz import QUIZ_LENGTH, count_questions, initial_ability, update_ability, pick_question, ability_label
from modules.generator import prepare_topic, generate_for_concept, GeneratorError
from modules.reports import full_profile
from modules.option_balancer import balance_topic
from modules.spaced import record as spaced_record

QUIZ_LENGTHS = (10, 20, 25, 30, 40, 50)

app = Flask(__name__)
app.secret_key = config.get_secret_key()


# Registered BEFORE init_security so that it runs AFTER the security headers are set.
@app.after_request
def allow_recording_playback(response):
    csp = response.headers.get("Content-Security-Policy")
    if csp and request.path.startswith("/mock-interview"):
        if "media-src" in csp:
            csp = csp.replace("media-src", "media-src blob:", 1)
        else:
            csp = csp.rstrip("; ") + "; media-src 'self' blob:"
        response.headers["Content-Security-Policy"] = csp
    return response


init_security(app)
app.register_blueprint(features_bp)
app.register_blueprint(interview_bp)
app.register_blueprint(mock_interview_bp)
app.register_blueprint(growth_bp)
app.register_blueprint(topic_map_bp)
app.register_blueprint(study_tools_bp)

# Runs under Gunicorn (Render) and locally.
init_db()
try:
    from modules.predictor import get_model
    get_model()
except Exception as e:
    print("Prediction model not ready:", e)

DUMMY_HASH = generate_password_hash("not-a-real-password")


@app.context_processor
def inject_user():
    return {"user": current_user(), "quiz_lengths": QUIZ_LENGTHS}


@app.errorhandler(HTTPException)
def http_error(e):
    if e.code == 413:
        if request.path.startswith("/interview"):
            message = "The file is too large. Please upload a resume of up to 1 MB."
        else:
            message = "The file is too large. Please upload a file (PDF, DOCX, or TXT) of up to 20 MB."
    else:
        message = e.description
    return render_template("error.html", code=e.code, message=message), e.code


@app.errorhandler(500)
def server_error(e):
    return render_template("error.html", code=500, message="Something went wrong on our side."), 500


# ---------------- AUTHENTICATION ----------------
@app.route("/")
def home():
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    if user["role"] == "teacher":
        return redirect(url_for("features.teacher"))
    return redirect(url_for("dashboard"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user():
        return redirect(url_for("home"))
    allow_teacher = bool(config.TEACHER_CODE)
    if request.method == "POST":
        name = clean_text(request.form.get("name", ""), 60)
        email = clean_text(request.form.get("email", ""), 120).lower()
        password = request.form.get("password", "")
        wants_teacher = request.form.get("role") == "teacher"
        problem = None
        if not valid_name(name):
            problem = "Enter a valid name (2-60 letters)."
        elif not valid_email(email):
            problem = "Enter a valid e-mail address."
        else:
            problem = password_problem(password)
        if not problem and wants_teacher:
            if not allow_teacher:
                problem = "Teacher self-registration is disabled. Ask the administrator to create your account."
            elif not hmac.compare_digest(request.form.get("teacher_code", ""), config.TEACHER_CODE):
                audit("teacher_register_failed", email, user_name=name, role="teacher")
                problem = "Wrong teacher code."
        if problem:
            flash(problem, "danger")
            return render_template("register.html", allow_teacher=allow_teacher), 400
        db = get_db()
        if db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone():
            db.close()
            flash("Email already registered.", "danger")
            return render_template("register.html", allow_teacher=allow_teacher), 400
        role = "teacher" if wants_teacher else "student"
        db.execute("INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
                   (name, email, generate_password_hash(password), role))
        db.commit()
        db.close()
        audit("register", f"{email} as {role}", user_name=name, role=role)
        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html", allow_teacher=allow_teacher)


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("home"))
    if request.method == "POST":
        email = clean_text(request.form.get("email", ""), 120).lower()
        password = request.form.get("password", "")[:128]
        wait = login_lock_minutes(email)
        if wait:
            audit("login_blocked", email, user_name=email)
            flash(f"Too many failed attempts. Try again in {wait} minute(s).", "danger")
            return render_template("login.html"), 429
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        db.close()
        ok = check_password_hash(user["password_hash"] if user else DUMMY_HASH, password) and user is not None
        record_login(email, ok)
        if ok:
            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"] or "student"
            session.permanent = True
            audit("login", email, user_id=user["id"], user_name=user["name"], role=session["role"])
            return redirect(url_for("home"))
        audit("login_failed", email, user_name=email)
        flash("Invalid email or password.", "danger")
        return render_template("login.html"), 401
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    audit("logout", "")
    session.clear()
    return redirect(url_for("login"))


# ---------------- STUDENT DASHBOARD ----------------
@app.route("/dashboard")
@student_required
def dashboard():
    profile = full_profile(session["user_id"])
    return render_template("dashboard.html", p=profile,
                           quick_topics=["Python Basics", "Arrays", "Recursion", "SQL"])


# ---------------- ADAPTIVE QUIZ ----------------
def top_up_questions(topic, wanted):
    """Ask the AI for extra questions until the topic has enough (stops if it cannot add more)."""
    db = get_db()
    concepts = [r[0] for r in db.execute(
        "SELECT DISTINCT subtopic FROM questions WHERE topic = ? AND subtopic != ''", (topic,))]
    db.close()
    random.shuffle(concepts)
    concepts = concepts or [topic]
    deadline = time.time() + 150
    empty_rounds = 0
    for i in range(12):
        have = count_questions(topic)
        if have >= wanted or time.time() > deadline or empty_rounds >= 2:
            break
        try:
            generate_for_concept(topic, concepts[i % len(concepts)], 8)
        except GeneratorError:
            break
        empty_rounds = 0 if count_questions(topic) > have else empty_rounds + 1


@app.route("/quiz/start", methods=["POST"])
@student_required
def quiz_start():
    topic = clean_topic(request.form.get("topic", ""))
    # Pre-test and post-test sessions are stored separately.
    kind = request.form.get("kind", "pre").strip().lower()
    if kind not in ("pre", "post"):
        kind = "pre"
    try:
        wanted = int(request.form.get("length", QUIZ_LENGTH))
    except ValueError:
        wanted = QUIZ_LENGTH
    if wanted not in QUIZ_LENGTHS:
        wanted = QUIZ_LENGTH
    if not topic:
        flash("Enter a topic of 2-60 characters.", "warning")
        return redirect(url_for("dashboard"))
    try:
        topic_name, warning = prepare_topic(topic)
    except GeneratorError as e:
        flash(f"Could not create a quiz for '{topic}': {e}. Check your API key or try a built-in topic.", "danger")
        return redirect(url_for("dashboard"))

    top_up_questions(topic_name, wanted)
    unfixed = balance_topic(topic_name)
    if unfixed:
        flash(f"{unfixed} question(s) in this topic still have a longer correct option (AI rewrite incomplete).", "warning")
    length = min(wanted, count_questions(topic_name))
    if warning:
        flash(warning, "warning")
    if length < wanted:
        flash(f"Only {length} of {wanted} questions are available right now. Try again later for more.", "warning")

    uid = session["user_id"]
    db = get_db()
    cur = db.execute("INSERT INTO quiz_sessions (user_id, topic, date, kind) VALUES (?, ?, ?, ?)",
                     (uid, topic_name, now_str(), kind))
    sid = cur.lastrowid
    db.commit()
    db.close()
    session["quiz"] = {"sid": sid, "topic": topic_name, "kind": kind, "length": length, "asked": [], "score": 0,
                       "current_qid": None, "started": 0, "ability": initial_ability(uid, topic_name),
                       "last_concept": None, "reason": ""}
    return redirect(url_for("quiz"))


@app.route("/quiz", methods=["GET", "POST"])
@student_required
def quiz():
    state = session.get("quiz")
    uid = session["user_id"]
    if not state:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        chosen = request.form.get("answer")
        qid = state["current_qid"]
        if chosen in ("A", "B", "C", "D") and qid:
            db = get_db()
            q = db.execute("SELECT * FROM questions WHERE id = ?", (qid,)).fetchone()
            if not q:
                db.close()
                session.pop("quiz", None)
                flash("Question not found. Please start again.", "warning")
                return redirect(url_for("dashboard"))
            is_correct = 1 if chosen == q["correct_answer"] else 0
            seconds = min(round(time.time() - state["started"], 1), 600)
            db.execute("""INSERT INTO attempts (user_id, session_id, question_id, chosen, is_correct, time_taken, date)
                          VALUES (?, ?, ?, ?, ?, ?, ?)""",
                       (uid, state["sid"], qid, chosen, is_correct, seconds, now_str()))
            db.commit()
            db.close()
            # Do not schedule pre/post assessment mistakes as revision items.
            if state.get("kind", "pre") not in ("pre", "post") or state.get("queue"):
                spaced_record(uid, qid, is_correct)
            state["asked"].append(qid)
            state["score"] += is_correct
            state["last_concept"] = q["subtopic"] or q["topic"]
            if not state.get("queue"):
                state["ability"] = update_ability(state["ability"], q["difficulty"], is_correct, seconds)
            state["current_qid"] = None
            session["quiz"] = state
        return redirect(url_for("quiz"))

    # Finish the quiz.
    if len(state["asked"]) >= state["length"]:
        db = get_db()
        db.execute("UPDATE quiz_sessions SET score = ?, total = ? WHERE id = ?",
                   (state["score"], len(state["asked"]), state["sid"]))
        db.commit()
        db.close()
        sid = state["sid"]
        session.pop("quiz")
        return redirect(url_for("quiz_result", sid=sid))

    # If the page is refreshed, show the current question again.
    if state["current_qid"]:
        db = get_db()
        q = db.execute("SELECT * FROM questions WHERE id = ?", (state["current_qid"],)).fetchone()
        db.close()
    else:
        if state.get("queue"):
            db = get_db()
            q = db.execute("SELECT * FROM questions WHERE id = ?",
                           (state["queue"][len(state["asked"])],)).fetchone()
            db.close()
            state["reason"] = "chosen from your mistakes and weak concepts"
        else:
            q, state["reason"] = pick_question(uid, state["topic"], state["ability"], state["asked"],
                                               state.get("last_concept"))
        if q is None:
            state["length"] = len(state["asked"])
            session["quiz"] = state
            return redirect(url_for("quiz"))
        state["current_qid"] = q["id"]

    state["started"] = time.time()
    session["quiz"] = state
    return render_template("quiz.html", q=q, number=len(state["asked"]) + 1, total=state["length"],
                           topic=state["topic"], reason=state.get("reason", ""),
                           level=ability_label(state.get("ability", 0.5)),
                           ability=round(state.get("ability", 0.5) * 100), fixed=bool(state.get("queue")))


# ---------------- QUIZ RESULT ----------------
@app.route("/quiz/result/<int:sid>")
@student_required
def quiz_result(sid):
    db = get_db()
    qs = db.execute("SELECT * FROM quiz_sessions WHERE id = ? AND user_id = ?", (sid, session["user_id"])).fetchone()
    if not qs:
        db.close()
        return redirect(url_for("dashboard"))
    rows = db.execute("""SELECT q.*, a.chosen, a.is_correct, a.time_taken FROM attempts a
                         JOIN questions q ON q.id = a.question_id WHERE a.session_id = ? ORDER BY a.id""",
                      (sid,)).fetchall()
    db.close()
    review = []
    for r in rows:
        options = {"A": r["option_a"], "B": r["option_b"], "C": r["option_c"], "D": r["option_d"]}
        review.append({"question": r["question"], "difficulty": r["difficulty"],
                       "concept": r["subtopic"] or r["topic"], "topic": r["topic"], "is_correct": r["is_correct"],
                       "your_letter": r["chosen"], "your_text": options.get(r["chosen"]),
                       "correct_letter": r["correct_answer"], "correct_text": options[r["correct_answer"]],
                       "explanation": r["explanation"], "time_taken": r["time_taken"]})
    avg_time = round(sum(r["time_taken"] or 0 for r in review) / len(review), 1) if review else 0
    if review and avg_time < 5:
        flash("You answered very quickly (under 5 seconds on average), so this score may not show real understanding.", "warning")
    return render_template("result.html", qs=qs, review=review, avg_time=avg_time)


# ---------------- APPLICATION START ----------------
if __name__ == "__main__":
    app.run(debug=config.DEBUG)