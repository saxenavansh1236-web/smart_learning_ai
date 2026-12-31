"""Progress tracking, engagement analysis and the early warning system."""
from datetime import date, timedelta
from database import get_db, ASSESSMENT_ONLY


def student_summary(user_id):
    """One dictionary with every number about a student that other modules need."""
    db = get_db()
    sessions = db.execute(
        f"SELECT score, total, topic FROM quiz_sessions WHERE user_id = ? AND total > 0 {ASSESSMENT_ONLY} ORDER BY id",
        (user_id,)).fetchall()
    practice = db.execute(
        f"SELECT COUNT(*) FROM quiz_sessions WHERE user_id = ? AND total > 0 AND NOT (1 = 1 {ASSESSMENT_ONLY})",
        (user_id,)).fetchone()[0]
    agg = db.execute(
        "SELECT COUNT(*) AS n, AVG(time_taken) AS t, SUM(is_correct) AS c FROM attempts WHERE user_id = ?",
        (user_id,)).fetchone()
    user = db.execute("SELECT attendance, attendance_set FROM users WHERE id = ?", (user_id,)).fetchone()
    days = {r[0] for r in db.execute(
        "SELECT DISTINCT substr(date, 1, 10) FROM attempts WHERE user_id = ?", (user_id,)) if r[0]}
    db.close()

    scores = [round(s["score"] * 100 / s["total"], 1) for s in sessions]
    labels = [f"#{i + 1} {s['topic'] or ''}".strip() for i, s in enumerate(sessions)]
    avg = round(sum(scores) / len(scores), 1) if scores else 0.0

    # trend = recent quizzes minus earlier quizzes (negative = scores are falling)
    if len(scores) >= 4:
        older = scores[:-2]
        trend = round(sum(scores[-2:]) / 2 - sum(older) / len(older), 1)
    elif len(scores) >= 2:
        trend = round(scores[-1] - scores[0], 1)
    else:
        trend = 0.0

    today = date.today()
    d = today if today.isoformat() in days else today - timedelta(days=1)
    streak = 0
    while d.isoformat() in days:
        streak += 1
        d -= timedelta(days=1)

    last = max(days) if days else None
    inactive = (today - date.fromisoformat(last)).days if last else None
    # attendance is only known after a teacher has entered it
    attendance = float(user["attendance"]) if user and user["attendance_set"] and user["attendance"] is not None else None
    total = agg["n"] or 0
    return {
        "quizzes": len(sessions), "practice_sessions": practice, "scores": scores, "labels": labels, "avg_score": avg, "trend": trend,
        "avg_time": round(agg["t"], 1) if agg["t"] else 0.0,
        "accuracy": round((agg["c"] or 0) * 100 / total, 1) if total else 0.0,
        "total_answers": total, "attendance": attendance,
        "active_days": len(days), "streak": streak, "days_inactive": inactive,
    }


def activity_calendar(user_id, days=35):
    """Number of answered questions per day for the last `days` days (for the dashboard heat map)."""
    db = get_db()
    counts = {r[0]: r[1] for r in db.execute(
        "SELECT substr(date, 1, 10), COUNT(*) FROM attempts WHERE user_id = ? GROUP BY 1", (user_id,))}
    db.close()
    today = date.today()
    out = []
    for i in range(days - 1, -1, -1):
        d = (today - timedelta(days=i)).isoformat()
        c = counts.get(d, 0)
        out.append({"date": d, "count": c, "level": 0 if c == 0 else 1 if c < 5 else 2 if c < 15 else 3})
    return out


def engagement(s):
    """Engagement score (0-100) from activity: active days, quizzes taken and streak."""
    score = min(s["active_days"], 5) * 8 + min(s["quizzes"], 5) * 6 + min(s["streak"], 3) * 10
    level = "High" if score >= 70 else ("Medium" if score >= 40 else "Low")
    return {"score": score, "level": level}


def early_warning(s, pred):
    """Rule-based early warning: collect the reasons why a student may be at risk."""
    if s["quizzes"] < 2:
        return {"level": "Not enough data", "flags": [], "color": "secondary"}
    flags = []
    if s["avg_score"] < 50:
        flags.append(f"Average score is low ({s['avg_score']}%)")
    if s["trend"] <= -15:
        flags.append(f"Recent quiz scores are dropping ({s['trend']} points)")
    if s["attendance"] is not None and s["attendance"] < 75:
        flags.append(f"Attendance is below 75% ({s['attendance']:.0f}%)")
    if s["days_inactive"] is not None and s["days_inactive"] >= 7:
        flags.append(f"No practice for {s['days_inactive']} days")
    if pred and pred["label"] == "At Risk":
        flags.append("The prediction model estimates the student is At Risk")
    level = "High" if len(flags) >= 2 else ("Medium" if flags else "Low")
    return {"level": level, "flags": flags, "color": {"High": "danger", "Medium": "warning", "Low": "success"}[level]}
