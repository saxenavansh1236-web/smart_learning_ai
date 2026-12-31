"""Performance prediction with machine learning.

Training data : data/student_performance.csv, built from the real UCI "Student Performance" dataset
                (1,044 students from two Portuguese schools, Cortez 2008, CC BY 4.0).
                If the file is missing, a synthetic practice dataset is used and clearly labelled.
Models        : Logistic Regression, Random Forest and Gradient Boosting are trained and compared.
Selection     : the model with the best cross-validated F1-score for the "At Risk" class is used.
Evaluation    : accuracy, precision, recall, F1 and confusion matrix on a 20% hold-out test set.
Explanation   : every prediction shows how much each factor pushed the probability up or down.
"""
import os
import csv
import math
import pickle
import random
import time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE, "models", "predictor.pkl")
CSV_PATH = os.path.join(BASE, "data", "student_performance.csv")
FEATURES = ["avg_score", "trend", "attendance", "study_effort"]
LABELS = {"avg_score": "Average quiz score", "trend": "Recent performance trend",
          "attendance": "Attendance", "study_effort": "Study effort (engagement)"}
MODEL_VERSION = 4
MAX_PROB = 0.97               # displayed probabilities are limited to 3%-97%: no estimate can be certain
_cache = {}


# ------------------------------------------------------------------ data
def make_synthetic(n=800):
    rnd = random.Random(42)
    X, y = [], []
    for _ in range(n):
        avg = min(100, max(0, rnd.gauss(56, 20)))
        trend = rnd.gauss(0, 12)
        att = min(100, max(0, rnd.gauss(90, 12)))
        effort = rnd.choice([0, 33, 67, 100])
        z = 0.08 * (avg - 45) + 0.03 * trend + 0.02 * (att - 85) + 0.01 * effort + rnd.gauss(0, 0.7)
        X.append([avg, trend, att, effort])
        y.append(1 if z > 0 else 0)
    return X, y


def load_training_data():
    if os.path.exists(CSV_PATH):
        try:
            X, y = [], []
            with open(CSV_PATH, newline="") as f:
                for row in csv.DictReader(f):
                    X.append([float(row[c]) for c in FEATURES])
                    y.append(int(row["passed"]))
            if len(X) >= 50 and len(set(y)) == 2:
                return X, y, "UCI Student Performance dataset (real data)"
        except Exception:
            pass
    X, y = make_synthetic()
    return X, y, "synthetic practice dataset (not real data)"


# ------------------------------------------------------------------ training and comparison
def build_models():
    """The three candidate models. Each one is calibrated (Platt scaling, 3-fold) so that a probability of
    80% really means about 80% of such students passed, instead of an over-confident raw score."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.calibration import CalibratedClassifierCV

    def calibrated(model):
        return CalibratedClassifierCV(model, method="sigmoid", cv=3)

    return {
        "Logistic Regression": calibrated(make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, class_weight="balanced"))),
        "Random Forest": calibrated(RandomForestClassifier(n_estimators=150, min_samples_leaf=3, class_weight="balanced", random_state=42)),
        "Gradient Boosting": calibrated(GradientBoostingClassifier(random_state=42)),
    }


def train_and_compare():
    from sklearn.model_selection import train_test_split, cross_val_score
    from sklearn.metrics import (accuracy_score, precision_recall_fscore_support, confusion_matrix,
                                 f1_score, make_scorer)
    from sklearn.inspection import permutation_importance

    X, y, source = load_training_data()
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    scorer = make_scorer(f1_score, pos_label=0)            # F1 of the "At Risk" class
    results = []
    for name, model in build_models().items():
        cv = cross_val_score(model, X_tr, y_tr, cv=5, scoring=scorer).mean()   # selection uses training data only
        model.fit(X_tr, y_tr)
        pred = model.predict(X_te)
        prec, rec, f1, _ = precision_recall_fscore_support(y_te, pred, pos_label=0, average="binary", zero_division=0)
        results.append({"name": name, "accuracy": round(accuracy_score(y_te, pred) * 100, 1),
                        "precision": round(prec * 100, 1), "recall": round(rec * 100, 1), "f1": round(f1 * 100, 1),
                        "cv_f1": round(cv * 100, 1),
                        "confusion": confusion_matrix(y_te, pred, labels=[0, 1]).tolist()})
    best = max(results, key=lambda r: r["cv_f1"])
    for r in results:
        r["best"] = r["name"] == best["name"]

    probe = build_models()[best["name"]].fit(X_tr, y_tr)
    imp = permutation_importance(probe, X_te, y_te, n_repeats=10, random_state=42, scoring="f1_macro")
    vals = [max(0.0, v) for v in imp.importances_mean]
    total = sum(vals) or 1.0
    importance = sorted(({"feature": f, "label": LABELS[f], "share": round(v * 100 / total, 1)}
                         for f, v in zip(FEATURES, vals)), key=lambda d: -d["share"])

    final = build_models()[best["name"]].fit(X, y)         # deployed model learns from all rows
    bundle = {"version": MODEL_VERSION, "features": FEATURES, "model": final, "best": best["name"],
              "results": results, "importance": importance, "source": source,
              "n_rows": len(X), "n_test": len(X_te), "pass_rate": round(sum(y) * 100 / len(y), 1),
              "means": [sum(c) / len(c) for c in zip(*X)], "trained": time.strftime("%Y-%m-%d %H:%M")}
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(bundle, f)
    return bundle


def get_model():
    if "bundle" in _cache:
        return _cache["bundle"]
    if os.path.exists(MODEL_PATH):
        try:
            with open(MODEL_PATH, "rb") as f:
                bundle = pickle.load(f)
            if bundle.get("version") == MODEL_VERSION and bundle.get("features") == FEATURES:
                _cache["bundle"] = bundle
                return bundle
        except Exception:
            pass                                           # old, damaged or incompatible file -> train again
    _cache["bundle"] = train_and_compare()
    return _cache["bundle"]


def model_report():
    """The comparison table for the Model Insights page (None if scikit-learn is not installed)."""
    try:
        return get_model()
    except Exception:
        return None


# ------------------------------------------------------------------ prediction
class RuleModel:
    """Simple formula used only when scikit-learn is missing, so the app still works."""
    classes_ = [0, 1]

    def predict_proba(self, rows):
        out = []
        for avg, trend, att, effort in rows:
            p = min(0.99, max(0.01, 0.5 + 0.012 * (avg - 56) + 0.004 * trend + 0.003 * (att - 94) + 0.001 * (effort - 32)))
            out.append([1 - p, p])
        return out


FALLBACK_MEANS = [56.1, 0.2, 94.5, 32.3]


def _logit(q):
    q = min(1 - 1e-4, max(1e-4, q))
    return math.log(q / (1 - q))


def _value_text(feature, x, assumed):
    if feature == "attendance":
        return "not entered yet (typical value assumed)" if assumed else f"{x:.0f}%"
    if feature == "avg_score":
        return f"{x:.0f}%"
    if feature == "trend":
        return f"{x:+.0f} points"
    return f"{x:.0f}/100"


def predict(s):
    """s = student_summary(). Returns None until the student has taken 2 quizzes."""
    if s["quizzes"] < 2:
        return None
    from modules.analytics import engagement
    try:
        bundle = get_model()
        model, means = bundle["model"], bundle["means"]
        info = {"model_name": bundle["best"], "source": bundle["source"], "n_rows": bundle["n_rows"],
                "accuracy": next(r["accuracy"] for r in bundle["results"] if r["best"]),
                "f1": next(r["f1"] for r in bundle["results"] if r["best"])}
    except Exception:
        model, means = RuleModel(), FALLBACK_MEANS
        info = {"model_name": "Rule-based formula (install scikit-learn)", "source": "fixed formula, not trained",
                "n_rows": 0, "accuracy": None, "f1": None}

    assumed = s["attendance"] is None
    x = [s["avg_score"], s["trend"], means[2] if assumed else s["attendance"], engagement(s)["score"]]
    rows = [x] + [[means[i] if j == i else x[j] for j in range(4)] for i in range(4)]   # one row per factor removed
    idx = list(model.classes_).index(1)
    probs = [float(q[idx]) for q in model.predict_proba(rows)]       # raw calibrated probabilities
    p = min(MAX_PROB, max(1 - MAX_PROB, probs[0]))                    # shown value is never 0% or 100%

    # Influence of each factor = change in log-odds when that factor is replaced by the average student's value.
    # Log-odds keep working even when the probability is close to 0% or 100%.
    effects = [_logit(probs[0]) - _logit(probs[i + 1]) for i in range(4)]
    total = sum(abs(e) for e in effects)
    factors = []
    for i, f in enumerate(FEATURES):
        share = round(effects[i] / total * 100) if total > 1e-9 else 0          # signed share of the total influence
        factors.append({"feature": f, "label": LABELS[f], "value": _value_text(f, x[i], assumed and f == "attendance"),
                        "impact": share, "impact_pp": round((probs[0] - probs[i + 1]) * 100, 1),
                        "direction": "up" if share > 3 else "down" if share < -3 else "neutral"})
    factors.sort(key=lambda d: -abs(d["impact"]))

    confidence = round(max(p, 1 - p) * 100, 1)
    return {
        "label": "Likely to Pass" if p >= 0.5 else "At Risk",
        "probability": round(p * 100, 1), "risk": round((1 - p) * 100, 1),
        "confidence": confidence,
        "confidence_label": "High" if confidence >= 80 else "Medium" if confidence >= 65 else "Low (close call)",
        "factors": factors, "attendance_assumed": assumed, **info,
        "disclaimer": ("This is a statistical estimate, not a guaranteed result. It compares your numbers with patterns "
                       "in a public dataset, and quiz scores are only a proxy for real exam marks."),
    }
