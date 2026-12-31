"""Closed-loop personalized learning and pre/post learning evaluation.

CLOSED LOOP (per weak concept):   diagnose -> plan -> practise -> RE-MEASURE -> adapt -> (repeat)
  1. A weak or missed concept opens a LEARNING CYCLE and its starting accuracy (pre) is saved.
  2. The student practises (quiz, concept practice, revision, tutor).
  3. Only the answers given AFTER the cycle started are measured (post accuracy).
  4. Decision: improved (post >= 70% after 3+ answers) | stalled (below 50% after 5+ answers: change the approach) | active.

PRE/POST EVALUATION (per topic):  the first quiz on a topic is the PRE-TEST, a later quiz started with the
'Take post-test' button is the POST-TEST. Gain = post - pre; normalised gain = gain / (100 - pre).
"""
from database import get_db, now_str, ASSESSMENT_ONLY
from modules.gap_detection import missed_concepts

MIN_POST = 3           # answers needed after the start before we judge progress
IMPROVED_AT = 70       # accuracy that closes a cycle as 'improved'
STALLED_BELOW = 50     # ... and below this after STALLED_MIN answers the cycle is 'stalled'
STALLED_MIN = 5


# ------------------------------------------------------------------ closed loop
def _answers_after(db, user_id, concept, after_id):
    row = db.execute("""SELECT COUNT(*) AS n, COALESCE(SUM(a.is_correct), 0) AS c
                        FROM attempts a JOIN questions q ON q.id = a.question_id
                        WHERE a.user_id = ? AND a.id > ? AND COALESCE(NULLIF(q.subtopic, ''), q.topic) = ?""",
                     (user_id, after_id, concept)).fetchone()
    return row["n"], row["c"]


def refresh(user_id):
    """Open a cycle for every concept with mistakes, then re-measure all open cycles."""
    db = get_db()
    open_concepts = {r["concept"] for r in db.execute(
        "SELECT concept FROM learning_cycles WHERE user_id = ? AND status IN ('active', 'stalled')", (user_id,))}
    last_attempt = db.execute("SELECT COALESCE(MAX(id), 0) FROM attempts WHERE user_id = ?", (user_id,)).fetchone()[0]
    for t in missed_concepts(user_id):
        if t["topic"] in open_concepts or t["accuracy"] >= IMPROVED_AT:
            continue
        db.execute("""INSERT INTO learning_cycles (user_id, concept, topic, pre_accuracy, pre_attempts, start_attempt_id, started)
                      VALUES (?,?,?,?,?,?,?)""", (user_id, t["topic"], t["main_topic"], t["accuracy"], t["attempted"],
                                                  last_attempt, now_str()))
    for cyc in db.execute("SELECT * FROM learning_cycles WHERE user_id = ? AND status IN ('active', 'stalled')", (user_id,)).fetchall():
        n, c = _answers_after(db, user_id, cyc["concept"], cyc["start_attempt_id"])
        acc = round(c * 100 / n, 1) if n else None
        status = "active"
        if n >= MIN_POST and acc is not None and acc >= IMPROVED_AT:
            status = "improved"
        elif n >= STALLED_MIN and acc is not None and acc < STALLED_BELOW:
            status = "stalled"
        db.execute("UPDATE learning_cycles SET post_accuracy = ?, post_attempts = ?, status = ?, closed = ? WHERE id = ?",
                   (acc, n, status, now_str() if status == "improved" else None, cyc["id"]))
    db.commit()
    db.close()


def _next_step(c):
    n, acc = c["post_attempts"] or 0, c["post_accuracy"]
    if c["status"] == "improved":
        return "improved", f"Improved from {c['pre_accuracy']:.0f}% to {acc:.0f}%. This concept is closed."
    if c["status"] == "stalled":
        return "tutor", "Not improving yet. Ask the tutor for a simple example and review the prerequisites, then practise again."
    if n < MIN_POST:
        return "practice", f"Answer {MIN_POST - n} more question(s) on this concept so progress can be measured."
    return "practice", f"Now {acc:.0f}%. Keep practising until you reach {IMPROVED_AT}%."


def loop_summary(user_id):
    db = get_db()
    rows = db.execute("""SELECT * FROM learning_cycles WHERE user_id = ?
                         ORDER BY CASE status WHEN 'stalled' THEN 0 WHEN 'active' THEN 1 ELSE 2 END, id DESC""", (user_id,)).fetchall()
    db.close()
    cycles = []
    for r in rows:
        action, text = _next_step(r)
        pre, post = r["pre_accuracy"] or 0, r["post_accuracy"]
        gain = round(post - pre, 1) if post is not None else None
        norm = round((post - pre) / (100 - pre) * 100) if post is not None and pre < 100 else None
        cycles.append({"id": r["id"], "concept": r["concept"], "topic": r["topic"], "status": r["status"],
                       "pre": round(pre), "post": round(post) if post is not None else None,
                       "post_attempts": r["post_attempts"] or 0, "gain": gain, "norm_gain": norm,
                       "action": action, "next_step": text, "started": (r["started"] or "")[:10]})
    measured = [c for c in cycles if c["norm_gain"] is not None]
    return {"cycles": cycles,
            "active": sum(1 for c in cycles if c["status"] == "active"),
            "stalled": sum(1 for c in cycles if c["status"] == "stalled"),
            "improved": sum(1 for c in cycles if c["status"] == "improved"),
            "avg_norm_gain": round(sum(c["norm_gain"] for c in measured) / len(measured)) if measured else None}


def class_loop_counts():
    db = get_db()
    rows = db.execute("""SELECT status, COUNT(*) AS n FROM learning_cycles c JOIN users u ON u.id = c.user_id
                         WHERE u.role = 'student' GROUP BY status""").fetchall()
    db.close()
    d = {r["status"]: r["n"] for r in rows}
    return {"active": d.get("active", 0), "stalled": d.get("stalled", 0), "improved": d.get("improved", 0)}


# ------------------------------------------------------------------ pre / post evaluation
def topic_evaluations(user_id):
    """For each quiz topic: pre-test %, post-test %, gain and normalised gain."""
    db = get_db()
    sessions = db.execute(f"""SELECT id, topic, score, total, kind, date FROM quiz_sessions
                              WHERE user_id = ? AND total > 0 {ASSESSMENT_ONLY} ORDER BY id""", (user_id,)).fetchall()
    by_topic = {}
    for s in sessions:
        by_topic.setdefault(s["topic"], []).append(s)
    rows = []
    for topic, ss in by_topic.items():
        pre = ss[0]                                                   # the first quiz on a topic is the pre-test
        posts = [s for s in ss[1:] if s["kind"] == "post"]
        post = posts[-1] if posts else None
        last_pre_attempt = db.execute("SELECT COALESCE(MAX(id), 0) FROM attempts WHERE session_id = ?", (pre["id"],)).fetchone()[0]
        practice = db.execute("""SELECT COUNT(*) FROM attempts a JOIN questions q ON q.id = a.question_id
                                 WHERE a.user_id = ? AND q.topic = ? AND a.session_id != ? AND a.id > ?""",
                              (user_id, topic, pre["id"], last_pre_attempt)).fetchone()[0]
        pre_pct = round(pre["score"] * 100 / pre["total"])
        post_pct = round(post["score"] * 100 / post["total"]) if post else None
        gain = post_pct - pre_pct if post_pct is not None else None
        norm = round(gain / (100 - pre_pct) * 100) if gain is not None and pre_pct < 100 else None
        rows.append({"topic": topic, "pre": pre_pct, "pre_date": (pre["date"] or "")[:10], "post": post_pct,
                     "post_date": (post["date"] or "")[:10] if post else None, "gain": gain, "norm_gain": norm,
                     "practice_answers": practice, "can_post": practice >= 5, "quizzes": len(ss)})
    db.close()
    return rows


def gain_summary(evals, loop):
    measured = [e for e in evals if e["gain"] is not None]
    return {"topics": len(evals), "measured": len(measured),
            "avg_gain": round(sum(e["gain"] for e in measured) / len(measured)) if measured else None,
            "avg_norm_gain": round(sum(e["norm_gain"] for e in measured if e["norm_gain"] is not None) /
                                   max(1, sum(1 for e in measured if e["norm_gain"] is not None))) if measured else None,
            "concepts_improved": loop["improved"]}


def pre_test_for(user_id, topic):
    """The pre-test result of a topic (used on the result page of a post-test)."""
    for e in topic_evaluations(user_id):
        if e["topic"] == topic:
            return e
    return None