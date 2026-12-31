"""Revision with spaced repetition (Leitner boxes).

A wrong answer goes to box 0 and is due again after 1 day. Each correct revision moves
the question up a box, so it comes back after 3, 7, 14 and 30 days. After the last box
the question is considered learned and removed.
"""
from datetime import date, timedelta
from database import get_db, today_str

INTERVALS = [1, 3, 7, 14, 30]       # days until the next revision for box 0..4


def record(user_id, question_id, is_correct):
    """Call this after every answered question."""
    db = get_db()
    row = db.execute("SELECT * FROM reviews WHERE user_id = ? AND question_id = ?",
                     (user_id, question_id)).fetchone()
    today = date.today()
    if not is_correct:
        due = (today + timedelta(days=INTERVALS[0])).isoformat()
        if row:
            db.execute("UPDATE reviews SET box = 0, due_date = ? WHERE id = ?", (due, row["id"]))
        else:
            db.execute("INSERT INTO reviews (user_id, question_id, box, due_date) VALUES (?,?,0,?)",
                       (user_id, question_id, due))
    elif row:
        box = row["box"] + 1
        if box >= len(INTERVALS):
            db.execute("DELETE FROM reviews WHERE id = ?", (row["id"],))     # learned!
        else:
            due = (today + timedelta(days=INTERVALS[box])).isoformat()
            db.execute("UPDATE reviews SET box = ?, due_date = ? WHERE id = ?", (box, due, row["id"]))
    db.commit()
    db.close()


def _query(user_id, only_due, limit=None):
    sql = """SELECT q.*, r.box AS box, r.due_date AS due_date
             FROM reviews r JOIN questions q ON q.id = r.question_id
             WHERE r.user_id = ?"""
    params = [user_id]
    if only_due:
        sql += " AND r.due_date <= ?"
        params.append(today_str())
    sql += " ORDER BY r.due_date, r.id"
    if limit:
        sql += " LIMIT ?"
        params.append(limit)
    db = get_db()
    rows = db.execute(sql, params).fetchall()
    db.close()
    return rows


def due_questions(user_id, limit=10):
    return _query(user_id, True, limit)


def pending_questions(user_id, limit=None):
    """Every question waiting in the revision boxes (due or not)."""
    return _query(user_id, False, limit)


def due_count(user_id):
    return len(_query(user_id, True))
