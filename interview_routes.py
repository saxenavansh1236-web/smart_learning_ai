"""Resume interview practice routes."""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, abort

from auth_utils import student_required
from security import audit, clean_text
from modules.generator import GeneratorError
from modules import interview as iv

bp = Blueprint("interview", __name__, url_prefix="/interview")


@bp.route("/")
@student_required
def home():
    return render_template("interview.html", sets=iv.list_sets(session["user_id"]))


@bp.route("/generate", methods=["POST"])
@student_required
def generate():
    uid = session["user_id"]
    if iv.sets_created_last_hour(uid) >= iv.SETS_PER_HOUR:
        flash(f"You can create {iv.SETS_PER_HOUR} interview sets per hour. Practise the ones you have, then try again later.", "warning")
        return redirect(url_for("interview.home"))
    role = clean_text(request.form.get("role", ""), 80).replace('"', "'")
    upload = request.files.get("resume")
    try:
        if upload and upload.filename:
            resume = iv.extract_text(upload.filename, upload.read(iv.MAX_FILE_BYTES + 1))
        else:
            resume = iv.clean_resume(request.form.get("resume_text", ""))
        set_id = iv.generate_set(uid, resume, role)
    except iv.ResumeError as e:
        flash(str(e), "danger")
        return redirect(url_for("interview.home"))
    except GeneratorError as e:
        flash(f"Could not create the interview questions: {e}", "danger")
        return redirect(url_for("interview.home"))
    audit("interview_generated", f"set {set_id}")            # the resume text is never logged
    return redirect(url_for("interview.question", set_id=set_id, pos=1))


@bp.route("/<int:set_id>")
@student_required
def start(set_id):
    uid = session["user_id"]
    if not iv.get_set(uid, set_id):
        abort(404)
    questions, done = iv.get_questions(set_id), iv.attempt_map(uid, set_id)
    for q in questions:                                      # continue where the student stopped
        if q["id"] not in done:
            return redirect(url_for("interview.question", set_id=set_id, pos=q["pos"]))
    return redirect(url_for("interview.result", set_id=set_id))


@bp.route("/<int:set_id>/q/<int:pos>", methods=["GET", "POST"])
@student_required
def question(set_id, pos):
    uid = session["user_id"]
    s = iv.get_set(uid, set_id)
    questions = iv.get_questions(set_id)
    if not s or pos < 1 or pos > len(questions):
        abort(404)
    q = questions[pos - 1]
    if request.method == "POST":
        choice = request.form.get("answer")
        if choice in ("A", "B", "C", "D"):
            iv.record_answer(uid, set_id, q, choice)
        return redirect(url_for("interview.question", set_id=set_id, pos=pos))
    attempt = iv.attempt_map(uid, set_id).get(q["id"])
    options = [(l, iv.option_text(q, l)) for l in "ABCD"]
    return render_template("interview_q.html", s=s, q=q, pos=pos, total=len(questions), attempt=attempt, options=options,
                           level_label=iv.LEVEL_LABEL, levels=iv.LEVELS,
                           chosen_text=iv.option_text(q, attempt["chosen"]) if attempt else None,
                           correct_text=iv.option_text(q, q["correct_answer"]))


@bp.route("/<int:set_id>/result")
@student_required
def result(set_id):
    uid = session["user_id"]
    s = iv.get_set(uid, set_id)
    if not s:
        abort(404)
    return render_template("interview_result.html", s=s, r=iv.summary(uid, set_id))


@bp.route("/<int:set_id>/restart", methods=["POST"])
@student_required
def restart(set_id):
    if not iv.get_set(session["user_id"], set_id):
        abort(404)
    iv.restart_set(session["user_id"], set_id)
    return redirect(url_for("interview.question", set_id=set_id, pos=1))


@bp.route("/<int:set_id>/delete", methods=["POST"])
@student_required
def delete(set_id):
    iv.delete_set(session["user_id"], set_id)
    flash("Interview set deleted.", "success")
    return redirect(url_for("interview.home"))
