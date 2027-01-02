"""Settings. Values come from environment variables or an optional .env file (never from the code)."""
import os
import secrets

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def read_env_text(path):
    """Read the .env file whatever Windows saved it as (UTF-8, UTF-8 with BOM, or UTF-16 from PowerShell's '>')."""
    with open(path, "rb") as f:
        raw = f.read()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", errors="ignore")
    return raw.decode("utf-8-sig", errors="ignore")


def load_env_file(path=None):
    """Read KEY=VALUE lines from .env (if it exists). Values in .env WIN over old environment variables,
    so a forgotten key from an earlier session (for example an old Claude key) cannot be used by mistake."""
    path = path or os.path.join(BASE_DIR, ".env")
    if not os.path.exists(path):
        return
    for line in read_env_text(path).splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.lower().startswith("export "):
            line = line[7:]
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and value:
            os.environ[key] = value


load_env_file()

PRODUCTION = os.environ.get("APP_ENV", "development").lower() == "production"
DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1" and not PRODUCTION     # never debug in production
SESSION_HOURS = int(os.environ.get("SESSION_HOURS", "2"))
MAX_LOGIN_FAILURES = 5          # wrong passwords allowed ...
LOCKOUT_MINUTES = 10            # ... within this many minutes, then the account is locked for a while
AI_MESSAGES_PER_HOUR = 30       # tutor messages per student per hour (protects the API key quota)

# Teachers are normally created by an administrator with:  python manage.py create-teacher
# Self-registration as teacher is ON only if a strong invite code is set in the environment.
_code = os.environ.get("TEACHER_CODE", "").strip()
TEACHER_CODE = _code if len(_code) >= 10 and _code.upper() != "TEACH2026" else ""



import os
import secrets
from pathlib import Path


def get_secret_key():
    # Production: always use a persistent environment variable
    secret = os.environ.get("SECRET_KEY")

    if secret:
        return secret

    # Never attempt to write files on Vercel
    if os.environ.get("VERCEL"):
        raise RuntimeError(
            "SECRET_KEY environment variable is missing on Vercel."
        )

    # Local development: use the local secret file
    path = Path(__file__).resolve().parent / ".secret_key"

    if path.exists():
        return path.read_text(encoding="utf-8").strip()

    secret = secrets.token_urlsafe(48)

    path.write_text(secret, encoding="utf-8")

    try:
        os.chmod(path, 0o600)
    except OSError:
        pass

    return secret
