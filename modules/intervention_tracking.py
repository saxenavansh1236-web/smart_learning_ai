"""Teacher intervention tracking: log what the teacher did, then measure whether it helped.

When an intervention becomes 'done', the student's numbers at that moment are saved (baseline).
Later the current numbers are compared with the baseline, but only after the student has taken new quizzes.
"""
from database import get_db, now_str, ASSESSMENT_ONLY
from modules.analytics import student_summary, early_warning
from modules.gap_detection import topic_accuracy
from modules.predictor import predict

STATUSES = ("planned", "done", "dismissed")
RISK_RANK = {"Low": 0, "Medium": 1, "High": 2}


def _metrics(student_id, concept):
    s = student_summary(student_id)
    risk = early_warning(s, predict(s))["level"]
    concept_acc = None
    if concept:
        concept_acc = next((t["accuracy"] for t in topic_accuracy(student_id) if t["topic"] == concept), None)
    db = get_db()
    last_session = db.execute("SELECT COALESCE(MAX(id), 0) FROM quiz_sessions WHERE user_id = ?", (student_id,)).fetchone()[0]
    db.close()
    return {"avg": s["avg_score"], "concept": concept_acc, "risk": risk, "session": last_session, "quizzes": s["quizzes"]}


def log_intervention(teacher, student_id, action, reason, concept, priority, status="planned", note=""):
    """Create an intervention, or update the open one with the same action for the same student."""
    status = status if status in STATUSES else "planned"
    db = get_db()
    existing = db.execute("""SELECT id FROM teacher_interventions
                             WHERE student_id = ? AND action = ? AND status IN ('planned', 'done')
                             ORDER BY id DESC LIMIT 1""", (student_id, action)).fetchone()
    db.close()
    if existing:
        update_intervention(existing["id"], status, note)
        return existing["id"], False
    m = _metrics(student_id, concept)
    db = get_db()
    cur = db.execute("""INSERT INTO teacher_interventions (student_id, teacher_id, teacher_name, concept, action, reason, priority,
                        status, note, created, updated, baseline_avg, baseline_concept, baseline_risk, baseline_session_id)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                     (student_id, teacher["id"], teacher["name"], concept, action[:300], (reason or "")[:300], priority,
                      status, note[:300], now_str(), now_str(), m["avg"], m["concept"], m["risk"], m["session"]))
    db.commit()
    new_id = cur.lastrowid
    db.close()
    return new_id, True


def update_intervention(intervention_id, status, note=""):
    status = status if status in STATUSES else "planned"
    db = get_db()
    row = db.execute("SELECT * FROM teacher_interventions WHERE id = ?", (intervention_id,)).fetchone()
    if not row:
        db.close()
        return False
    if status == "done" and row["status"] != "done":          # measure from the moment the action was really done
        m = _metrics(row["student_id"], row["concept"])
        db.execute("""UPDATE teacher_interventions SET baseline_avg = ?, baseline_concept = ?, baseline_risk = ?,
                      baseline_session_id = ? WHERE id = ?""", (m["avg"], m["concept"], m["risk"], m["session"], intervention_id))
    db.execute("UPDATE teacher_interventions SET status = ?, note = ?, updated = ? WHERE id = ?",
               (status, (note or row["note"] or "")[:300], now_str(), intervention_id))
    db.commit()
    db.close()
    return True


def outcome(row):
    """Compare the student's numbers now with the baseline. Returns a dict with the verdict and the numbers."""
    if row["status"] == "planned":
        return {"verdict": "Not done yet", "color": "secondary", "avg_now": None, "concept_now": None, "risk_now": None, "new_quizzes": 0}
    if row["status"] == "dismissed":
        return {"verdict": "Dismissed", "color": "secondary", "avg_now": None, "concept_now": None, "risk_now": None, "new_quizzes": 0}
    m = _metrics(row["student_id"], row["concept"])
    db = get_db()
    new_quizzes = db.execute(f"""SELECT COUNT(*) FROM quiz_sessions WHERE user_id = ? AND id > ? AND total > 0 {ASSESSMENT_ONLY}""",
                             (row["student_id"], row["baseline_session_id"] or 0)).fetchone()[0]
    db.close()
    result = {"avg_now": m["avg"], "concept_now": m["concept"], "risk_now": m["risk"], "new_quizzes": new_quizzes}
    if new_quizzes == 0:
        return {**result, "verdict": "Waiting for new quizzes", "color": "info"}
    better = (m["avg"] >= (row["baseline_avg"] or 0) + 5
              or (m["concept"] is not None and row["baseline_concept"] is not None and m["concept"] >= row["baseline_concept"] + 15)
              or (m["risk"] in RISK_RANK and row["baseline_risk"] in RISK_RANK and RISK_RANK[m["risk"]] < RISK_RANK[row["baseline_risk"]]))
    worse = (m["avg"] <= (row["baseline_avg"] or 0) - 5
             or (m["risk"] in RISK_RANK and row["baseline_risk"] in RISK_RANK and RISK_RANK[m["risk"]] > RISK_RANK[row["baseline_risk"]]))
    if better and not worse:
        return {**result, "verdict": "Improved", "color": "success"}
    if worse and not better:
        return {**result, "verdict": "Declined", "color": "danger"}
    return {**result, "verdict": "No clear change yet", "color": "warning"}


def list_interventions(student_id=None, limit=200):
    db = get_db()
    sql = """SELECT i.*, u.name AS student_name FROM teacher_interventions i JOIN users u ON u.id = i.student_id"""
    params = []
    if student_id:
        sql += " WHERE i.student_id = ?"
        params.append(student_id)
    rows = db.execute(sql + " ORDER BY i.id DESC LIMIT ?", (*params, limit)).fetchall()
    db.close()
    return [dict(r, outcome=outcome(r)) for r in rows]


def summary(items):
    verdicts = [i["outcome"]["verdict"] for i in items if i["status"] == "done"]
    improved, declined = verdicts.count("Improved"), verdicts.count("Declined")
    measured = improved + declined + verdicts.count("No clear change yet")
    return {"total": len(items), "planned": sum(1 for i in items if i["status"] == "planned"),
            "done": len(verdicts), "dismissed": sum(1 for i in items if i["status"] == "dismissed"),
            "improved": improved, "declined": declined, "waiting": verdicts.count("Waiting for new quizzes"),
            "success_rate": round(improved * 100 / measured) if measured else None}