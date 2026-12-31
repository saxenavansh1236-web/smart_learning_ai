"""Gamification: points, levels, badges and daily challenges."""
from database import get_db, today_str, ASSESSMENT_ONLY

LEVEL_NAMES = ["Beginner", "Learner", "Explorer", "Scholar", "Expert", "Master", "Legend"]
POINTS_PER_LEVEL = 250


def gamification(user_id, s):
    db = get_db()
    row = db.execute("SELECT COUNT(*) AS n, COALESCE(SUM(is_correct), 0) AS c FROM attempts WHERE user_id = ?",
                     (user_id,)).fetchone()
    sessions = db.execute(f"SELECT score, total, topic FROM quiz_sessions WHERE user_id = ? AND total > 0 {ASSESSMENT_ONLY}",
                          (user_id,)).fetchall()
    today = today_str()
    answers_today = db.execute(
        "SELECT COUNT(*) FROM attempts WHERE user_id = ? AND substr(date, 1, 10) = ?", (user_id, today)).fetchone()[0]
    quizzes_today = db.execute(
        f"SELECT COUNT(*) FROM quiz_sessions WHERE user_id = ? AND total > 0 AND substr(date, 1, 10) = ? {ASSESSMENT_ONLY}",
        (user_id, today)).fetchone()[0]
    db.close()

    perfect = sum(1 for x in sessions if x["score"] == x["total"] and x["total"] >= 5)
    topics = len({x["topic"] for x in sessions})

    # points: 10 per correct answer, 2 per wrong answer (effort), 50 per quiz, 100 per perfect quiz
    points = row["c"] * 10 + (row["n"] - row["c"]) * 2 + len(sessions) * 50 + perfect * 100
    level = points // POINTS_PER_LEVEL + 1
    badges = [
        {"icon": "🚀", "name": "First Steps", "desc": "Complete your first quiz", "earned": len(sessions) >= 1},
        {"icon": "📚", "name": "Dedicated", "desc": "Complete 5 quizzes", "earned": len(sessions) >= 5},
        {"icon": "🔥", "name": "On Fire", "desc": "Practise 3 days in a row", "earned": s["streak"] >= 3},
        {"icon": "🌟", "name": "Perfectionist", "desc": "Score 100% in a quiz", "earned": perfect >= 1},
        {"icon": "🧭", "name": "Explorer", "desc": "Try 3 different topics", "earned": topics >= 3},
        {"icon": "🎯", "name": "Sharp Mind", "desc": "80%+ accuracy over 20 answers",
         "earned": s["total_answers"] >= 20 and s["accuracy"] >= 80},
    ]
    return {
        "points": points, "level": level,
        "level_name": LEVEL_NAMES[min(level - 1, len(LEVEL_NAMES) - 1)],
        "progress": round((points % POINTS_PER_LEVEL) * 100 / POINTS_PER_LEVEL),
        "to_next": POINTS_PER_LEVEL - points % POINTS_PER_LEVEL,
        "badges": badges, "earned": sum(1 for b in badges if b["earned"]),
        "challenges": [
            {"title": "Answer 10 questions today", "progress": min(answers_today, 10), "target": 10},
            {"title": "Complete 1 quiz today", "progress": min(quizzes_today, 1), "target": 1},
        ],
    }
