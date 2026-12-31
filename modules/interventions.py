
"""Teacher interventions and automatic academic recommendations.

This module:
1. Tracks teacher interventions.
2. Saves student performance baselines when an intervention is completed.
3. Measures progress after new assessment quizzes.
4. Generates individual student recommendations.
5. Generates class-level recommendations.
"""

from database import get_db, now_str, ASSESSMENT_ONLY
from modules.analytics import student_summary, early_warning
from modules.gap_detection import topic_accuracy
from modules.predictor import predict


STATUSES = ("planned", "done", "dismissed")
RISK_RANK = {"Low": 0, "Medium": 1, "High": 2}


def _metrics(student_id, concept=None):
    """Collect the student's current academic performance."""

    summary = student_summary(student_id)
    prediction = predict(summary)
    warning = early_warning(summary, prediction)

    risk = warning.get("level", "Low")
    concept_accuracy = None

    if concept:
        concept_accuracy = next(
            (
                item["accuracy"]
                for item in topic_accuracy(student_id)
                if item["topic"] == concept
            ),
            None,
        )

    db = get_db()
    try:
        last_session = db.execute(
            """
            SELECT COALESCE(MAX(id), 0)
            FROM quiz_sessions
            WHERE user_id = ?
            """,
            (student_id,),
        ).fetchone()[0]
    finally:
        db.close()

    return {
        "avg": summary["avg_score"],
        "concept": concept_accuracy,
        "risk": risk,
        "session": last_session,
        "quizzes": summary["quizzes"],
    }


def log_intervention(
    teacher,
    student_id,
    action,
    reason,
    concept,
    priority,
    status="planned",
    note="",
):
    """Create an intervention or update an existing open intervention."""

    status = status if status in STATUSES else "planned"

    action = (action or "").strip()[:300]
    reason = (reason or "").strip()[:300]
    note = (note or "").strip()[:300]

    if not action:
        raise ValueError("Intervention action cannot be empty.")

    db = get_db()

    try:
        existing = db.execute(
            """
            SELECT id
            FROM teacher_interventions
            WHERE student_id = ?
              AND action = ?
              AND status IN ('planned', 'done')
            ORDER BY id DESC
            LIMIT 1
            """,
            (student_id, action),
        ).fetchone()
    finally:
        db.close()

    if existing:
        update_intervention(existing["id"], status, note)
        return existing["id"], False

    metrics = _metrics(student_id, concept)

    db = get_db()

    try:
        cursor = db.execute(
            """
            INSERT INTO teacher_interventions (
                student_id,
                teacher_id,
                teacher_name,
                concept,
                action,
                reason,
                priority,
                status,
                note,
                created,
                updated,
                baseline_avg,
                baseline_concept,
                baseline_risk,
                baseline_session_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                teacher["id"],
                teacher["name"],
                concept,
                action,
                reason,
                priority,
                status,
                note,
                now_str(),
                now_str(),
                metrics["avg"],
                metrics["concept"],
                metrics["risk"],
                metrics["session"],
            ),
        )

        db.commit()
        intervention_id = cursor.lastrowid

    finally:
        db.close()

    return intervention_id, True


def update_intervention(intervention_id, status, note=""):
    """Update intervention status and save a fresh baseline when marked done."""

    status = status if status in STATUSES else "planned"

    db = get_db()

    try:
        row = db.execute(
            """
            SELECT *
            FROM teacher_interventions
            WHERE id = ?
            """,
            (intervention_id,),
        ).fetchone()

        if not row:
            return False

        if status == "done" and row["status"] != "done":
            metrics = _metrics(row["student_id"], row["concept"])

            db.execute(
                """
                UPDATE teacher_interventions
                SET baseline_avg = ?,
                    baseline_concept = ?,
                    baseline_risk = ?,
                    baseline_session_id = ?
                WHERE id = ?
                """,
                (
                    metrics["avg"],
                    metrics["concept"],
                    metrics["risk"],
                    metrics["session"],
                    intervention_id,
                ),
            )

        updated_note = (note or row["note"] or "")[:300]

        db.execute(
            """
            UPDATE teacher_interventions
            SET status = ?,
                note = ?,
                updated = ?
            WHERE id = ?
            """,
            (status, updated_note, now_str(), intervention_id),
        )

        db.commit()
        return True

    finally:
        db.close()


def outcome(row):
    """Measure intervention outcome against the saved baseline."""

    if row["status"] == "planned":
        return {
            "verdict": "Not done yet",
            "color": "secondary",
            "avg_now": None,
            "concept_now": None,
            "risk_now": None,
            "new_quizzes": 0,
        }

    if row["status"] == "dismissed":
        return {
            "verdict": "Dismissed",
            "color": "secondary",
            "avg_now": None,
            "concept_now": None,
            "risk_now": None,
            "new_quizzes": 0,
        }

    metrics = _metrics(row["student_id"], row["concept"])

    db = get_db()

    try:
        new_quizzes = db.execute(
            f"""
            SELECT COUNT(*)
            FROM quiz_sessions
            WHERE user_id = ?
              AND id > ?
              AND total > 0
              {ASSESSMENT_ONLY}
            """,
            (
                row["student_id"],
                row["baseline_session_id"] or 0,
            ),
        ).fetchone()[0]
    finally:
        db.close()

    result = {
        "avg_now": metrics["avg"],
        "concept_now": metrics["concept"],
        "risk_now": metrics["risk"],
        "new_quizzes": new_quizzes,
    }

    if new_quizzes == 0:
        return {
            **result,
            "verdict": "Waiting for new quizzes",
            "color": "info",
        }

    baseline_avg = row["baseline_avg"] or 0
    baseline_concept = row["baseline_concept"]
    baseline_risk = row["baseline_risk"]

    better = (
        metrics["avg"] >= baseline_avg + 5
        or (
            metrics["concept"] is not None
            and baseline_concept is not None
            and metrics["concept"] >= baseline_concept + 15
        )
        or (
            metrics["risk"] in RISK_RANK
            and baseline_risk in RISK_RANK
            and RISK_RANK[metrics["risk"]] < RISK_RANK[baseline_risk]
        )
    )

    worse = (
        metrics["avg"] <= baseline_avg - 5
        or (
            metrics["risk"] in RISK_RANK
            and baseline_risk in RISK_RANK
            and RISK_RANK[metrics["risk"]] > RISK_RANK[baseline_risk]
        )
    )

    if better and not worse:
        return {
            **result,
            "verdict": "Improved",
            "color": "success",
        }

    if worse and not better:
        return {
            **result,
            "verdict": "Declined",
            "color": "danger",
        }

    return {
        **result,
        "verdict": "No clear change yet",
        "color": "warning",
    }


def list_interventions(student_id=None, limit=200):
    """Return interventions with student names and calculated outcomes."""

    db = get_db()

    try:
        sql = """
            SELECT
                i.*,
                u.name AS student_name
            FROM teacher_interventions i
            JOIN users u ON u.id = i.student_id
        """

        params = []

        if student_id is not None:
            sql += " WHERE i.student_id = ?"
            params.append(student_id)

        sql += " ORDER BY i.id DESC LIMIT ?"
        params.append(max(1, min(int(limit), 1000)))

        rows = db.execute(sql, tuple(params)).fetchall()

    finally:
        db.close()

    return [
        dict(row, outcome=outcome(row))
        for row in rows
    ]


def summary(items):
    """Calculate intervention dashboard statistics."""

    verdicts = [
        item["outcome"]["verdict"]
        for item in items
        if item["status"] == "done"
    ]

    improved = verdicts.count("Improved")
    declined = verdicts.count("Declined")

    measured = (
        improved
        + declined
        + verdicts.count("No clear change yet")
    )

    return {
        "total": len(items),
        "planned": sum(
            1 for item in items
            if item["status"] == "planned"
        ),
        "done": len(verdicts),
        "dismissed": sum(
            1 for item in items
            if item["status"] == "dismissed"
        ),
        "improved": improved,
        "declined": declined,
        "waiting": verdicts.count("Waiting for new quizzes"),
        "success_rate": (
            round(improved * 100 / measured)
            if measured
            else None
        ),
    }


def student_actions(s, pred, weak_topics, repeated_mistakes):
    """Generate actionable recommendations for an individual student."""

    actions = []

    warning = early_warning(s, pred)
    risk = warning.get("level", "Low")

    if risk == "High":
        actions.append({
            "title": "Immediate teacher support",
            "reason": "Student has a high academic risk.",
            "priority": "High",
        })

    elif risk == "Medium":
        actions.append({
            "title": "Monitor student progress",
            "reason": "Student needs additional academic attention.",
            "priority": "Medium",
        })

    for topic in (weak_topics or [])[:3]:
        actions.append({
            "title": f"Improve {topic.get('topic', 'weak topic')}",
            "reason": "Student is struggling with this topic.",
            "priority": "High",
        })

    if repeated_mistakes:
        actions.append({
            "title": "Practice repeated mistakes",
            "reason": "Student is repeatedly making similar mistakes.",
            "priority": "Medium",
        })

    return actions


def class_actions(weak_concepts, rows):
    """Generate recommendations for the entire class."""

    actions = []

    for concept in (weak_concepts or [])[:5]:
        actions.append({
            "title": (
                f"Conduct revision on "
                f"{concept.get('topic', 'weak concept')}"
            ),
            "reason": (
                "Multiple students need improvement "
                "in this concept."
            ),
            "priority": (
                "High" if concept.get("weak") else "Medium"
            ),
        })

    high_risk = sum(
        1
        for row in (rows or [])
        if row.get("warn", {}).get("level") == "High"
    )

    if high_risk:
        actions.append({
            "title": "Organize additional support sessions",
            "reason": (
                f"{high_risk} students have high academic risk."
            ),
            "priority": "High",
        })

    return actions
