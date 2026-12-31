"""Administrator commands (run in the project folder).

  python manage.py create-teacher   create a teacher account (or promote an existing user)
  python manage.py list-teachers    show all teacher accounts
  python manage.py train-model      train and compare the ML models again
  python manage.py check-ai         check that your Gemini key is found and works
"""
import argparse
import getpass
import sys

from werkzeug.security import generate_password_hash

from database import get_db, init_db
from security import valid_email, valid_name, password_problem, audit


def create_teacher():
    init_db()
    name = input("Teacher name: ").strip()
    email = input("Teacher e-mail: ").strip().lower()
    if not valid_name(name) or not valid_email(email):
        sys.exit("Invalid name or e-mail.")
    password = getpass.getpass("Password (8+ characters, letters and numbers): ")
    if password != getpass.getpass("Repeat password: "):
        sys.exit("Passwords do not match.")
    problem = password_problem(password)
    if problem:
        sys.exit(problem)

    db = get_db()
    existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if existing:
        if input("This e-mail already exists. Make it a teacher and set the new password? (y/n): ").lower() != "y":
            sys.exit("Cancelled.")
        db.execute("UPDATE users SET role = 'teacher', name = ?, password_hash = ? WHERE id = ?",
                   (name, generate_password_hash(password), existing["id"]))
    else:
        db.execute("INSERT INTO users (name, email, password_hash, role) VALUES (?,?,?,'teacher')",
                   (name, email, generate_password_hash(password)))
    db.commit()
    db.close()
    audit("teacher_created_cli", email, user_name=name, role="teacher")
    print(f"Teacher account ready: {email}")


def list_teachers():
    init_db()
    db = get_db()
    for r in db.execute("SELECT id, name, email FROM users WHERE role = 'teacher' ORDER BY id"):
        print(f"{r['id']:>3}  {r['name']}  <{r['email']}>")
    db.close()


def train_model():
    import os
    from modules.predictor import train_and_compare, MODEL_PATH
    if os.path.exists(MODEL_PATH):
        os.remove(MODEL_PATH)
    b = train_and_compare()
    print(f"Trained on {b['n_rows']} rows ({b['source']}). Selected: {b['best']}")
    print(f"{'Model':22}{'Acc':>7}{'Prec':>7}{'Rec':>7}{'F1':>7}{'CV-F1':>8}   (Precision/Recall/F1 are for the At Risk class)")
    for r in b["results"]:
        print(f"{r['name']:22}{r['accuracy']:>7}{r['precision']:>7}{r['recall']:>7}{r['f1']:>7}{r['cv_f1']:>8}"
              + ("   <- selected" if r["best"] else ""))


def check_ai():
    """Explains exactly what the app sees: where .env should be, whether the key is found, and tests it live."""
    import os
    import config
    from modules.generator import call_ai, GeneratorError, redact
    env_path = os.path.join(config.BASE_DIR, ".env")
    print("Project folder :", config.BASE_DIR)
    if os.path.exists(env_path):
        print(".env file      : FOUND at", env_path)
        names = []
        for line in config.read_env_text(env_path).splitlines():
            if "=" in line and not line.strip().startswith("#"):
                names.append(line.split("=", 1)[0].replace("export ", "").strip())
        print("Settings inside:", ", ".join(names) or "(none)")
        close = [n for n in names if "GEMINI" in n.upper() or "GOOGLE" in n.upper()]
        if close and "GEMINI_API_KEY" not in close:
            print("  Problem: the name must be exactly GEMINI_API_KEY (found:", ", ".join(close) + ")")
    else:
        print(".env file      : NOT FOUND. Create a file named exactly .env in this folder (next to app.py).")
        wrong = [n for n in (".env.txt", "env", "env.txt", ".env.example") if os.path.exists(os.path.join(config.BASE_DIR, n))]
        if wrong:
            print("  Found instead:", ", ".join(wrong), "(these names are NOT read; rename to .env)")
    provider = os.environ.get("AI_PROVIDER", "gemini").strip().lower()
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    print("AI provider    :", provider)
    if provider == "claude":
        print("ANTHROPIC key  :", "found" if os.environ.get("ANTHROPIC_API_KEY") else "NOT FOUND")
    else:
        print("GEMINI_API_KEY :", f"found ({len(key)} characters, starts with {key[:4]}...)" if key else "NOT FOUND")
    if not (key or provider == "claude"):
        print("\nFix: add this line to the .env file, save it, and run this check again:\n  GEMINI_API_KEY=your-key-here")
        return
    print("\nTesting the AI (a few seconds)...")
    try:
        answer = call_ai("Reply with the single word OK.", json_mode=False, max_wait=40, per_request=20)
        print("AI replied      :", answer.strip()[:40])
        print("\nEverything works. Start the app with: python app.py")
    except GeneratorError as e:
        print("AI test failed  :", redact(str(e))[:300])
        print("The key was found, but Gemini rejected it, is busy, or the internet is not working.\nIf the message above mentions a key or permission, create a new key at aistudio.google.com and paste it without spaces.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Smart Learning administrator commands")
    parser.add_argument("command", choices=["create-teacher", "list-teachers", "train-model", "check-ai"])
    cmd = parser.parse_args().command
    {"create-teacher": create_teacher, "list-teachers": list_teachers, "train-model": train_model, "check-ai": check_ai}[cmd]()