"""Adaptive quiz engine.

Instead of "correct = harder, wrong = easier", every next question is chosen with a score that uses:
  1. previous accuracy        -> starting ability estimate for the topic
  2. question difficulty      -> the ability estimate is updated after each answer (Elo-style)
  3. response time            -> a fast correct answer counts more, a very fast wrong one is treated as a slip
  4. concept mastery          -> questions from weak concepts are preferred
  5. repeated mistakes        -> concepts the student keeps missing, and questions answered wrong before, get a bonus
"""
import math
import random
from database import get_db
from modules.gap_detection import topic_accuracy, repeated_mistakes

QUIZ_LENGTH = 10
DIFF_VALUE = {"easy": 0.25, "medium": 0.5, "hard": 0.75}
EXPECTED_SECONDS = {"easy": 15, "medium": 25, "hard": 40}     # time a typical student needs


def count_questions(topic):
    db = get_db()
    n = db.execute("SELECT COUNT(*) FROM questions WHERE topic = ?", (topic,)).fetchone()[0]
    db.close()
    return n


def ability_label(ability):
    return "Beginner" if ability < 0.4 else ("Intermediate" if ability < 0.65 else "Advanced")


def initial_ability(user_id, topic):
    """Start from the accuracy of the student's last 20 answers in this topic (0.5 if there are none)."""
    db = get_db()
    rows = db.execute("""SELECT a.is_correct FROM attempts a JOIN questions q ON q.id = a.question_id
                         WHERE a.user_id = ? AND q.topic = ? ORDER BY a.id DESC LIMIT 20""",
                      (user_id, topic)).fetchall()
    db.close()
    if not rows:
        return 0.5
    accuracy = sum(r[0] for r in rows) / len(rows)
    return round(0.3 + 0.5 * accuracy, 3)


def expected_correct(ability, difficulty):
    """Probability that a student with this ability answers a question of this difficulty correctly."""
    return 1 / (1 + math.exp(-(ability - DIFF_VALUE[difficulty]) * 5))


def update_ability(ability, difficulty, is_correct, seconds):
    p = expected_correct(ability, difficulty)
    expected_t = EXPECTED_SECONDS[difficulty]
    seconds = max(float(seconds or 0), 1.0)
    if is_correct:
        speed = max(0.6, min(1.4, expected_t / seconds))        # fast correct answer = more credit
    else:
        speed = 0.7 if seconds < 0.3 * expected_t else 1.0      # extremely fast wrong answer = probably a slip
    return round(max(0.05, min(0.95, ability + 0.2 * (is_correct - p) * speed)), 3)


def pick_question(user_id, topic, ability, asked_ids, last_concept=None):
    """Choose the best next question. Returns (question_row, reason_text), or (None, '')."""
    db = get_db()
    rows = db.execute("SELECT * FROM questions WHERE topic = ?", (topic,)).fetchall()
    history = {r["question_id"]: (r["w"], r["c"]) for r in db.execute(
        """SELECT question_id, COUNT(*) - SUM(is_correct) AS w, SUM(is_correct) AS c
           FROM attempts WHERE user_id = ? GROUP BY question_id""", (user_id,))}
    db.close()
    candidates = [q for q in rows if q["id"] not in asked_ids]
    if not candidates:
        return None, ""

    mastery = {t["topic"]: t for t in topic_accuracy(user_id)}
    repeated = {t["topic"] for t in repeated_mistakes(user_id)}
    target = min(0.95, ability + 0.05)                          # slightly above current level
    best, best_score, best_reason = None, -9, ""
    for q in candidates:
        concept = q["subtopic"] or q["topic"]
        reasons = [f"fits your level ({ability_label(ability)})"]
        score = 1 - abs(DIFF_VALUE[q["difficulty"]] - target) * 2
        m = mastery.get(concept)
        need = (1 - m["accuracy"] / 100) if m else 0.5
        score += 0.8 * need
        if m and m["status"] == "weak":
            reasons.append(f"targets a weak concept: {concept} ({m['accuracy']}%)")
        elif not m:
            reasons.append(f"new concept: {concept}")
        if concept in repeated:
            score += 0.3
            reasons.append(f"you keep missing {concept}")
        wrong, right = history.get(q["id"], (0, 0))
        if wrong and not right:
            score += 0.4
            reasons.append("you answered this one wrong before")
        elif right and not wrong:
            score -= 0.25
        if concept == last_concept:
            score -= 0.15
        score += random.random() * 0.05
        if score > best_score:
            best, best_score, best_reason = q, score, "; ".join(reasons)
    return best, best_reason
