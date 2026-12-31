"""Explainable AI report: why the model gave this prediction and what could help."""

ACTIONS = {
    "avg_score": "Practise your weakest concept a little every day{concept}.",
    "trend": "Open Revision and fix your recent mistakes before the next quiz.",
    "attendance": "Improve attendance and ask your teacher for the material you missed.",
    "study_effort": "Build a daily practice streak: even 10 minutes a day raises engagement.",
}


def _real_problem(feature, s):
    """A factor can pull the estimate down slightly without being a problem; only advise on real ones."""
    from modules.analytics import engagement
    if feature == "avg_score":
        return s["avg_score"] < 60
    if feature == "trend":
        return s["trend"] < 0
    if feature == "attendance":
        return s["attendance"] is not None and s["attendance"] < 85
    if feature == "study_effort":
        return engagement(s)["score"] < 70
    return False


def explain_prediction(s, pred, weak):
    """Returns None if there is no prediction yet."""
    if not pred:
        return None
    if s["attendance"] is None:
        attendance = "Attendance: not entered by the teacher yet (a typical value is assumed)"
    else:
        attendance = f"Attendance: {s['attendance']:.0f}%" + (" (low)" if s["attendance"] < 75 else "")
    trend = s["trend"]
    performance = "Improving" if trend >= 5 else "Declining" if trend <= -5 else "Stable"
    main_weak = weak[0] if weak else None
    bullets = [
        attendance,
        f"Average quiz score: {s['avg_score']:.0f}%",
        f"Recent performance: {performance} ({trend:+.0f} points)",
        f"Main weak concept: {main_weak['topic']} ({main_weak['accuracy']}%)" if main_weak
        else "Main weak concept: none detected yet",
    ]
    concept_text = f" ({main_weak['topic']})" if main_weak else ""
    actions = [ACTIONS[f["feature"]].format(concept=concept_text)
               for f in pred["factors"] if f["impact"] < -5 and _real_problem(f["feature"], s)][:3]
    if main_weak and not any("weakest" in a for a in actions):
        actions.append(f"Take the practice plan for {main_weak['topic']} on the Learning Path page.")
    if not actions:
        actions = ["Keep going: your numbers support a pass. Keep the daily practice habit."]
    return {"headline": pred["label"], "bullets": bullets, "actions": actions,
            "factors": pred["factors"], "note": pred["disclaimer"]}
