"""Run this in the project folder:  python check_files.py
It checks that every file of the new version is present AND is the new version (not an old copy)."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# path -> text that only the NEW version of that file contains (None = the file only has to exist)
EXPECTED = {
    "app.py": "interview_bp",
    "features.py": "concept_practice",
    "security.py": "def csrf_field",
    "auth_utils.py": "student_required",
    "config.py": "WIN over",
    "manage.py": "create-teacher",
    "database.py": "interview_sets",
    "questions_data.py": None,
    "concepts_data.py": "CONCEPT_RULES",
    "requirements.txt": "pypdf",
    "env.example": "AI_PROVIDER",
    "modules/__init__.py": None,
    "interview_routes.py": "Blueprint(\"interview\"",
    "modules/interview.py": "def extract_text",
    "templates/interview.html": "Practise interviews",
    "templates/interview_q.html": "Real-world example",
    "templates/interview_result.html": "Skills to revise",
    "modules/generator.py": "pick_provider",
    "modules/ai_client.py": "call_ai",
    "modules/quiz.py": "update_ability",
    "modules/gap_detection.py": "repeated_mistakes",
    "modules/analytics.py": "practice_sessions",
    "modules/predictor.py": "MODEL_VERSION = 4",
    "modules/explain.py": "_real_problem",
    "modules/interventions.py": "revision session on",
    "modules/gamification.py": "ASSESSMENT_ONLY",
    "modules/spaced.py": None,
    "modules/planner.py": "concept_plan",
    "modules/tutor.py": "tutor_memory",
    "modules/reports.py": "next_action",
    "data/student_performance.csv": "avg_score",
    "templates/base.html": "Interview Prep",
    "templates/_styles.html": ".sidebar",
    "templates/dashboard.html": "Concept mastery",
    "templates/login.html": "csrf_field",
    "templates/register.html": "csrf_field",
    "templates/quiz.html": "Why this question",
    "templates/result.html": "does not count as a quiz",
    "templates/chat.html": "Tutor suggestions",
    "templates/path.html": "Practice plan",
    "templates/plan.html": "csrf_field",
    "templates/revision.html": "csrf_field",
    "templates/careers.html": "csrf_field",
    "templates/report.html": "Why this prediction",
    "templates/teacher.html": "Class-wide",
    "templates/model.html": "Model comparison",
    "templates/audit.html": "Audit Log",
    "templates/error.html": "code",
}


def main():
    bad = []
    for path, marker in EXPECTED.items():
        full = os.path.join(HERE, *path.split("/"))
        if not os.path.exists(full):
            status = "MISSING"
        elif marker is None:
            status = "ok"
        else:
            try:
                with open(full, encoding="utf-8", errors="ignore") as f:
                    status = "ok" if marker in f.read() else "OLD VERSION"
            except OSError:
                status = "UNREADABLE"
        if status != "ok":
            bad.append((path, status))
    print(f"Folder checked: {HERE}\n")
    if not bad:
        print("All files are present and up to date.")
        print("Next: pip install flask scikit-learn pypdf   then   python app.py")
        return
    print(f"{len(bad)} file(s) need attention:\n")
    for path, status in bad:
        print(f"  {status:12} {path}")
    print("\nDownload these files again and copy them to the folders shown, replacing the old ones.")
    print("(The data folder may have to be created.)")


if __name__ == "__main__":
    main()
