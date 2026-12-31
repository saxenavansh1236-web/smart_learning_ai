"""Builds the complete profile of a student (dashboard, report, teacher view)."""
from modules.analytics import student_summary, engagement, early_warning, activity_calendar
from modules.gap_detection import (missed_concepts, topic_accuracy, detect_weak_topics, detect_strong_topics,
                                   repeated_mistakes, recent_mistakes)
from modules.predictor import predict
from modules.explain import explain_prediction
from modules.gamification import gamification
from modules.spaced import due_count


def advice(p):
    tips = []
    if p["weak"]:
        tips.append("Revise these concepts for about 20 minutes a day: "
                    + ", ".join(t["topic"] for t in p["weak"][:4]) + ".")
    if p["pred"] and p["pred"]["label"] == "At Risk":
        tips.append("The model estimates a risk of poor results, so extra practice is recommended.")
    if p["warn"]["level"] == "High":
        tips.append("Please talk with the student about the study routine and attendance.")
    if p["eng"]["level"] == "Low":
        tips.append("Encourage regular practice: one short quiz every day builds the habit.")
    return tips or ["Good progress. Keep the daily practice habit going."]


def next_action(p):
    """The single most useful thing the student can do next."""
    if p["due"]:
        return {"type": "revision", "title": "Revise your mistakes", "text": f"{p['due']} question(s) are due for revision."}
    target = (p["repeated"] or p["weak"] or p["missed"] or [None])[0]
    if target:
        return {"type": "concept", "title": f"Practise {target['topic']}", "concept": target["topic"],
                "topic": target["main_topic"],
                "text": f"{target['wrong']} wrong answer(s), {target['accuracy']}% accuracy. A focused practice will help."}
    if not p["topics"]:
        return {"type": "search", "title": "Take your first quiz", "text": "Search a topic above to begin."}
    return {"type": "search", "title": "Try a new topic", "text": "No weak concepts right now. Challenge yourself with a new topic."}


def full_profile(user_id):
    s = student_summary(user_id)
    pred = predict(s)
    weak = detect_weak_topics(user_id)
    p = {"s": s, "topics": topic_accuracy(user_id), "weak": weak, "strong": detect_strong_topics(user_id),
         "repeated": repeated_mistakes(user_id), "mistakes": recent_mistakes(user_id, 3), "pred": pred,
         "warn": early_warning(s, pred), "eng": engagement(s), "game": gamification(user_id, s),
         "due": due_count(user_id), "activity": activity_calendar(user_id), "missed": missed_concepts(user_id)}
    p["explain"] = explain_prediction(s, pred, weak)
    p["advice"] = advice(p)
    p["next"] = next_action(p)
    return p


def summary_text(name, p):
    """Plain text version of the report (used for the e-mail to parents)."""
    s = p["s"]
    att = f"{s['attendance']:.0f}%" if s["attendance"] is not None else "not recorded"
    lines = [f"Progress report for {name}", "", f"Quizzes taken: {s['quizzes']}", f"Average score: {s['avg_score']}%",
             f"Attendance: {att}", f"Engagement: {p['eng']['level']}"]
    if p["pred"]:
        lines.append(f"Prediction (an estimate, not a guarantee): {p['pred']['label']}, "
                     f"{p['pred']['probability']}% chance of passing, confidence {p['pred']['confidence_label']}")
    if p["explain"]:
        lines += ["Reasons:"] + [f"- {b}" for b in p["explain"]["bullets"]]
    lines.append(f"Early warning level: {p['warn']['level']}")
    if p["strong"]:
        lines.append("Strong concepts: " + ", ".join(t["topic"] for t in p["strong"]))
    lines += ["", "Advice:"] + [f"- {a}" for a in p["advice"]]
    return "\n".join(lines)