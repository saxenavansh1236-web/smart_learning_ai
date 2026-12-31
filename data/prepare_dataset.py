"""Convert the UCI 'Student Performance' dataset into the format used by this project.

Source : Cortez, P. (2008). Student Performance. UCI Machine Learning Repository.
         https://doi.org/10.24432/C5TG7T   (License: CC BY 4.0)
Input  : student-mat.csv and student-por.csv (download them from UCI and put them in this folder)
Output : student_performance.csv with the columns the prediction model uses:

  avg_score    = mean of period grades G1 and G2, as a percentage      (app: average quiz score)
  trend        = (G2 - G1) as percentage points                        (app: score trend)
  attendance   = 100 - absences * 100 / 80, at least 0                 (app: attendance entered by teacher)
  study_effort = (studytime - 1) / 3 * 100  (studytime is 1..4)        (app: engagement score)
  passed       = 1 if final grade G3 >= 10 (out of 20), else 0         (target)

Run:  python data/prepare_dataset.py
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ["student-mat.csv", "student-por.csv"]
SESSIONS = 80          # assumed number of classes in a term, used to turn absences into attendance %


def clamp(x, lo=0.0, hi=100.0):
    return max(lo, min(hi, x))


def main():
    rows = []
    for name in FILES:
        path = os.path.join(HERE, name)
        if not os.path.exists(path):
            print(f"Missing {name}, skipping")
            continue
        with open(path, newline="", encoding="utf-8") as f:
            sample = f.read(2048)
            f.seek(0)
            delimiter = ";" if sample.count(";") > sample.count(",") else ","
            for r in csv.DictReader(f, delimiter=delimiter):
                g1, g2, g3 = (float(r[k]) for k in ("G1", "G2", "G3"))
                rows.append({
                    "avg_score": round((g1 + g2) / 2 / 20 * 100, 2),
                    "trend": round((g2 - g1) / 20 * 100, 2),
                    "attendance": round(clamp(100 - float(r["absences"]) * 100 / SESSIONS), 2),
                    "study_effort": round((float(r["studytime"]) - 1) / 3 * 100, 2),
                    "passed": 1 if g3 >= 10 else 0,
                })
    out = os.path.join(HERE, "student_performance.csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["avg_score", "trend", "attendance", "study_effort", "passed"])
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} rows to {out}")


if __name__ == "__main__":
    main()
