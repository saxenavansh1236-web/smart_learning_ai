"""Roadmaps, concept map (knowledge graph), learning gain (pre/post), and teacher intervention tracking."""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, abort

from auth_utils import student_required, teacher_required, current_user
from database import get_db
from security import audit, clean_text
from modules.generator import GeneratorError
from modules import roadmap as rm
from modules import intervention_tracking as tracking
from modules import notes as nt
from modules.knowledge_graph import graph_for_user, grouped_levels, next_concepts
from modules.learning_loop import refresh, loop_summary, topic_evaluations, gain_summary, class_loop_counts

bp = Blueprint("growth", __name__)


# ------------------------------------------------------------------ roadmaps
@bp.route("/roadmap")
@student_required
def roadmap_home():
    return render_template("roadmap.html", roadmaps=rm.list_roadmaps(session["user_id"]), goals=rm.builtin_goals())


@bp.route("/roadmap/generate", methods=["POST"])
@student_required
def roadmap_generate():
    uid = session["user_id"]
    try:
        rid = rm.create_roadmap(uid, request.form.get("goal", ""), request.form.get("use_ai") == "1")
    except GeneratorError as e:
        flash(str(e), "danger")
        return redirect(url_for("growth.roadmap_home"))
    audit("roadmap_created", f"roadmap {rid}")
    return redirect(url_for("growth.roadmap_view", rid=rid))


@bp.route("/roadmap/<int:rid>")
@student_required
def roadmap_view(rid):
    uid = session["user_id"]
    road = rm.get_roadmap(uid, rid)
    if not road:
        abort(404)
    stages = rm.stages_with_state(uid, rid)
    done = sum(1 for s in stages if s["done"])
    weeks_left = sum(s["weeks"] for s in stages if not s["done"])
    current = next((s for s in stages if s["state"] == "available"), None)
    return render_template("roadmap_view.html", road=road, stages=stages, done=done, total=len(stages),
                           weeks_left=weeks_left, current=current)


@bp.route("/roadmap/<int:rid>/stage/<int:sid>/toggle", methods=["POST"])
@student_required
def roadmap_toggle(rid, sid):
    if not rm.toggle_stage(session["user_id"], rid, sid):
        abort(404)
    return redirect(url_for("growth.roadmap_view", rid=rid) + f"#stage-{sid}")


@bp.route("/roadmap/<int:rid>/delete", methods=["POST"])
@student_required
def roadmap_delete(rid):
    rm.delete_roadmap(session["user_id"], rid)
    flash("Roadmap deleted.", "success")
    return redirect(url_for("growth.roadmap_home"))


# ------------------------------------------------------------------ concept map
@bp.route("/graph")
@student_required
def graph():
    nodes = graph_for_user(session["user_id"])
    return render_template("graph.html", levels=grouped_levels(nodes), nodes=nodes,
                           ready=next_concepts(session["user_id"]),
                           counts={s: sum(1 for n in nodes if n["state"] == s) for s in ("mastered", "learning", "weak", "ready", "locked")})


# ------------------------------------------------------------------ learning gain (closed loop + pre/post)
@bp.route("/gain")
@student_required
def gain():
    uid = session["user_id"]
    refresh(uid)
    loop = loop_summary(uid)
    evals = topic_evaluations(uid)
    return render_template("gain.html", loop=loop, evals=evals, summary=gain_summary(evals, loop))


# ------------------------------------------------------------------ teacher: intervention tracking
@bp.route("/teacher/interventions")
@teacher_required
def interventions():
    items = tracking.list_interventions()
    return render_template("interventions.html", items=items, summary=tracking.summary(items), loops=class_loop_counts())


@bp.route("/teacher/intervention/log", methods=["POST"])
@teacher_required
def intervention_log():
    try:
        student_id = int(request.form["student_id"])
    except (KeyError, ValueError):
        abort(400)
    db = get_db()
    st = db.execute("SELECT name FROM users WHERE id = ? AND role = 'student'", (student_id,)).fetchone()
    db.close()
    action = clean_text(request.form.get("action", ""), 300)
    priority = request.form.get("priority", "Medium")
    if not st or not action or priority not in ("High", "Medium", "Low"):
        flash("That action could not be saved.", "danger")
        return redirect(url_for("features.teacher"))
    status = request.form.get("status", "planned")
    teacher = current_user()
    iid, created = tracking.log_intervention(teacher, student_id, action, clean_text(request.form.get("reason", ""), 300),
                                             clean_text(request.form.get("concept", ""), 80) or None, priority, status)
    audit("intervention_logged" if created else "intervention_updated", f"{st['name']} (id {student_id}): {action[:80]} -> {status}")
    flash(f"Saved as {status}. Track the result on the Interventions page.", "success")
    return redirect(url_for("features.teacher"))


@bp.route("/teacher/intervention/<int:iid>/update", methods=["POST"])
@teacher_required
def intervention_update(iid):
    status = request.form.get("status", "planned")
    if not tracking.update_intervention(iid, status, clean_text(request.form.get("note", ""), 300)):
        abort(404)
    audit("intervention_updated", f"intervention {iid} -> {status}")
    flash("Intervention updated.", "success")
    return redirect(url_for("growth.interventions"))


# ------------------------------------------------------------------ notes & question explainer (English + Hinglish)
@bp.route("/notes")
@student_required
def notes_home():
    return render_template("notes.html", guides=nt.list_guides(session["user_id"]))


@bp.route("/notes/explain", methods=["POST"])
@student_required
def notes_explain():
    uid = session["user_id"]
    upload = request.files.get("notes_file")
    pasted = request.form.get("notes_text", "")
    subject = clean_text(request.form.get("subject", ""), 60)
    try:
        pages_read = 0
        if upload and upload.filename:
            data = upload.read(nt.MAX_NOTES_FILE_BYTES + 1)
            text, pages_read = nt.extract_notes_file(upload.filename, data, return_meta=True)
            source_type = "file"
        else:
            text = nt.clean_notes_text(pasted)
            source_type = "text"
        gid = nt.create_guide(uid, text, source_type=source_type, subject_hint=subject, pages_read=pages_read)
    except (nt.NotesError, GeneratorError) as e:
        flash(str(e), "danger")
        return redirect(url_for("growth.notes_home"))
    audit("notes_explained", f"note_guide {gid} ({source_type})")
    return redirect(url_for("growth.notes_view", nid=gid))


@bp.route("/notes/<int:nid>")
@student_required
def notes_view(nid):
    guide = nt.get_guide(session["user_id"], nid)
    if not guide:
        abort(404)
    return render_template("notes_view.html", g=guide)


@bp.route("/notes/<int:nid>/delete", methods=["POST"])
@student_required
def notes_delete(nid):
    nt.delete_guide(session["user_id"], nid)
    flash("Notes guide deleted.", "success")
    return redirect(url_for("growth.notes_home"))