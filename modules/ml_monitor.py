"""ML monitoring for teachers: what the model predicts for the real students of this app, and whether their
numbers look like the data the model learned from (data drift)."""
from database import get_db
from modules.analytics import student_summary, engagement
from modules.predictor import predict, get_model, FEATURES, LABELS


def monitor():
    try:
        bundle = get_model()
        stats = bundle["feature_stats"]
    except Exception:
        return None
    db = get_db()
    students = db.execute("SELECT id FROM users WHERE role = 'student'").fetchall()
    db.close()
    counts = {"Likely to Pass": 0, "At Risk": 0}
    confidences, values = [], {f: [] for f in FEATURES}
    waiting = 0
    for st in students:
        s = student_summary(st["id"])
        pred = predict(s)
        if not pred:
            waiting += 1
            continue
        counts[pred["label"]] += 1
        confidences.append(pred["confidence"])
        values["avg_score"].append(s["avg_score"])
        values["trend"].append(s["trend"])
        values["study_effort"].append(engagement(s)["score"])
        if s["attendance"] is not None:
            values["attendance"].append(s["attendance"])
    drift = []
    for f in FEATURES:
        v, train = values[f], stats[f]
        mean = sum(v) / len(v) if v else None
        z = round((mean - train["mean"]) / train["std"], 2) if v and train["std"] else None
        drift.append({"feature": f, "label": LABELS[f], "train_mean": round(train["mean"], 1), "train_std": round(train["std"], 1),
                      "app_mean": round(mean, 1) if mean is not None else None, "n": len(v), "z": z,
                      "status": "no data yet" if z is None else ("shifted" if abs(z) > 1 else "similar")})
    total = sum(counts.values())
    return {"students": len(students), "predicted": total, "waiting": waiting, "counts": counts,
            "at_risk_rate": round(counts["At Risk"] * 100 / total) if total else None,
            "avg_confidence": round(sum(confidences) / len(confidences), 1) if confidences else None, "drift": drift,
            "shifted": [d["label"] for d in drift if d["status"] == "shifted"]}