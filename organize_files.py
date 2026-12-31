"""Builds a correct project folder from the files you downloaded.

Usage (Windows PowerShell):
    cd $HOME\\Downloads
    python organize_files.py

It looks through your Downloads folder (3 levels deep), finds the newest copy of every project file
(it ignores old copies by checking for text that only the new version contains), and copies each file
into the right folder inside  Downloads\\smart_learning_new .  Your original files are not touched.

Options:  --source "C:\\folder to search"   --out "C:\\folder to create"
"""
import argparse
import os
import re
import sys
from pathlib import Path
import shutil

# target path inside the project -> text that only the NEW version of the file contains (None = any file with that name)
TARGETS = {
    "app.py": "interview_bp", "features.py": "concept_practice", "security.py": "def csrf_field",
    "auth_utils.py": "student_required", "config.py": "WIN over", "manage.py": "create-teacher",
    "database.py": "interview_sets", "questions_data.py": "Extra questions", "concepts_data.py": "CONCEPT_RULES",
    "requirements.txt": "pypdf", "env.example": "AI_PROVIDER", "README.md": "Cortez",
    "check_files.py": "EXPECTED",
    "interview_routes.py": "Blueprint(\"interview\"", "modules/interview.py": "def extract_text",
    "templates/interview.html": "Practise interviews", "templates/interview_q.html": "Real-world example",
    "templates/interview_result.html": "Skills to revise",
    "modules/generator.py": "pick_provider", "modules/ai_client.py": "def ask_ai",
    "modules/quiz.py": "update_ability", "modules/gap_detection.py": "repeated_mistakes",
    "modules/analytics.py": "practice_sessions", "modules/predictor.py": "MODEL_VERSION = 4",
    "modules/explain.py": "_real_problem", "modules/interventions.py": "revision session on",
    "modules/gamification.py": "POINTS_PER_LEVEL", "modules/spaced.py": "INTERVALS",
    "modules/planner.py": "concept_plan", "modules/tutor.py": "tutor_memory", "modules/reports.py": "next_action",
    "data/student_performance.csv": "study_effort", "data/prepare_dataset.py": "SESSIONS", "data/README.txt": "UCI",
    "templates/base.html": "Interview Prep", "templates/_styles.html": ".sidebar", "templates/dashboard.html": "Concept mastery", "templates/login.html": "csrf_field",
    "templates/register.html": "csrf_field", "templates/quiz.html": "Why this question",
    "templates/result.html": "does not count as a quiz", "templates/chat.html": "Tutor suggestions",
    "templates/path.html": "Practice plan", "templates/plan.html": "csrf_field", "templates/revision.html": "csrf_field",
    "templates/careers.html": "csrf_field", "templates/report.html": "Why this prediction",
    "templates/teacher.html": "Class-wide", "templates/model.html": "Model comparison",
    "templates/audit.html": "Audit Log", "templates/error.html": "Page not found",
}
SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "__pycache__", "site-packages", "AppData"}
MAX_DEPTH = 3


def clean_name(name):
    """'auth_utils (1).py' -> 'auth_utils.py' (browsers add (1) to repeated downloads)."""
    return re.sub(r" \(\d+\)(?=\.[^.]+$)", "", name)


def has_marker(path, marker):
    if marker is None:
        return True
    try:
        return marker in path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False


def find_candidates(source, out):
    wanted = {Path(t).name: t for t in TARGETS}
    found = {}
    source = source.resolve()
    for root, dirs, files in os.walk(source):
        depth = len(Path(root).resolve().relative_to(source).parts)
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and (Path(root) / d).resolve() != out.resolve()] if depth < MAX_DEPTH else []
        for f in files:
            name = clean_name(f)
            if name in wanted:
                found.setdefault(wanted[name], []).append(Path(root) / f)
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=str(Path.home() / "Downloads"))
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    source = Path(args.source)
    out = Path(args.out) if args.out else source / "smart_learning_new"
    if not source.is_dir():
        sys.exit(f"Folder not found: {source}")
    if len({Path(t).name for t in TARGETS}) != len(TARGETS):
        sys.exit("Internal error: duplicate file names")

    print(f"Searching: {source}\nCreating : {out}\n")
    candidates = find_candidates(source, out)
    missing, old = [], []
    for target, marker in TARGETS.items():
        files = sorted(candidates.get(target, []), key=lambda p: p.stat().st_mtime, reverse=True)   # newest first
        good = next((p for p in files if has_marker(p, marker)), None)
        if good is None:
            (old if files else missing).append(target)
            continue
        dest = out / Path(*target.split("/"))
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(good, dest)
    (out / "modules").mkdir(parents=True, exist_ok=True)
    (out / "modules" / "__init__.py").write_text("", encoding="utf-8")
    (out / "models").mkdir(exist_ok=True)

    copied = len(TARGETS) - len(missing) - len(old)
    print(f"Copied {copied} of {len(TARGETS)} files.")
    if old:
        print("\nOnly an OLD version was found for these files (download them again):")
        for t in old:
            print("   ", t)
    if missing:
        print("\nNot found at all (download them from the chat):")
        for t in missing:
            print("   ", t)
    if not old and not missing:
        print("\nEverything is in place.")
        print("Next steps:")
        print(f'   cd "{out}"')
        print("   pip install flask scikit-learn pypdf")
        print("   copy env.example .env      (then put your GEMINI_API_KEY in .env)")
        print("   python app.py")
        print("Optional: to keep your old accounts and quiz history, copy your old database.db into this folder.")
    else:
        print("\nAfter downloading the files above, run this script again.")


if __name__ == "__main__":
    main()
