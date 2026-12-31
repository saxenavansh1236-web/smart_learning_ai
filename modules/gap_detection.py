"""Concept-level learning gap detection.

Every question belongs to a concept (for example "Loops", "Joins"), so a student who scores well
in Python overall can still be shown as weak in "Loops". A concept needs at least 2 attempts before
it is called weak, average or strong; with fewer attempts it is marked "new" (not enough data).
"""
from database import get_db

MIN_ATTEMPTS = 2
WEAK_BELOW = 50
STRONG_FROM = 80
ORDER = {"weak": 0, "average": 1, "strong": 2, "new": 3}


def _status(attempted, accuracy):
    if attempted < MIN_ATTEMPTS:
        return "new"
    if accuracy < WEAK_BELOW:
        return "weak"
    return "strong" if accuracy >= STRONG_FROM else "average"


def _accuracy(where_sql, params):
    """accuracy = correct / attempted x 100, per concept (sub-topic, or topic if there is none)."""
    db = get_db()
    rows = db.execute(f"""
        SELECT COALESCE(NULLIF(q.subtopic, ''), q.topic) AS label, MIN(q.topic) AS main_topic,
               COUNT(*) AS attempted, SUM(a.is_correct) AS correct
        FROM attempts a
        JOIN questions q ON q.id = a.question_id
        JOIN users u ON u.id = a.user_id
        {where_sql}
        GROUP BY label
    """, params).fetchall()
    db.close()
    out = []
    for r in rows:
        acc = round(r["correct"] * 100 / r["attempted"], 1)
        out.append({"topic": r["label"], "main_topic": r["main_topic"], "attempted": r["attempted"],
                    "correct": r["correct"], "wrong": r["attempted"] - r["correct"],
                    "accuracy": acc, "status": _status(r["attempted"], acc)})
    out.sort(key=lambda t: (ORDER[t["status"]], t["accuracy"], t["topic"]))
    return out


def topic_accuracy(user_id):
    """All concepts the student has attempted: weak first, then average, strong, and 'new'."""
    return _accuracy("WHERE a.user_id = ?", (user_id,))


def class_accuracy():
    """Same calculation over every student (teacher dashboard)."""
    return _accuracy("WHERE u.role = 'student'", ())


def detect_weak_topics(user_id):
    return [t for t in topic_accuracy(user_id) if t["status"] == "weak"]


def detect_strong_topics(user_id):
    return [t for t in topic_accuracy(user_id) if t["status"] == "strong"]


def repeated_mistakes(user_id, min_wrong=2):
    """Concepts where the student has been wrong at least min_wrong times, most mistakes first."""
    rows = [t for t in topic_accuracy(user_id) if t["wrong"] >= min_wrong]
    return sorted(rows, key=lambda t: -t["wrong"])


def missed_concepts(user_id):
    """Concepts with at least one wrong answer (even if there are too few attempts to call them 'weak').
    Most wrong answers first, then lowest accuracy. Used for 'practice from my mistakes'."""
    rows = [t for t in topic_accuracy(user_id) if t["wrong"] >= 1]
    return sorted(rows, key=lambda t: (-t["wrong"], t["accuracy"], t["topic"]))


def recent_mistakes(user_id, limit=4):
    """The last wrong answers with what the student chose and what was correct."""
    db = get_db()
    rows = db.execute("""
        SELECT q.question, q.option_a, q.option_b, q.option_c, q.option_d, q.correct_answer,
               a.chosen, q.topic, COALESCE(NULLIF(q.subtopic, ''), q.topic) AS concept
        FROM attempts a JOIN questions q ON q.id = a.question_id
        WHERE a.user_id = ? AND a.is_correct = 0 ORDER BY a.id DESC LIMIT ?
    """, (user_id, limit)).fetchall()
    db.close()
    out = []
    for r in rows:
        opts = {"A": r["option_a"], "B": r["option_b"], "C": r["option_c"], "D": r["option_d"]}
        out.append({"question": r["question"], "concept": r["concept"], "topic": r["topic"],
                    "chosen": opts.get(r["chosen"]), "correct": opts[r["correct_answer"]]})
    return out


def class_weak_concepts():
    """For every concept: how many students are weak in it (needs >= MIN_ATTEMPTS attempts each)."""
    db = get_db()
    rows = db.execute("""
        SELECT a.user_id AS uid, COALESCE(NULLIF(q.subtopic, ''), q.topic) AS label,
               COUNT(*) AS n, SUM(a.is_correct) AS c
        FROM attempts a JOIN questions q ON q.id = a.question_id JOIN users u ON u.id = a.user_id
        WHERE u.role = 'student' GROUP BY a.user_id, label
    """).fetchall()
    db.close()
    data = {}
    for r in rows:
        if r["n"] < MIN_ATTEMPTS:
            continue
        d = data.setdefault(r["label"], {"topic": r["label"], "students": 0, "weak": 0})
        d["students"] += 1
        if r["c"] * 100 / r["n"] < WEAK_BELOW:
            d["weak"] += 1
    return sorted(data.values(), key=lambda d: (-d["weak"], d["topic"]))