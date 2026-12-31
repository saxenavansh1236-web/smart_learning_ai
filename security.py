"""Security helpers: CSRF protection, security headers, login rate limiting, audit log, input validation."""
import hmac
import math
import re
import secrets
import time

from flask import g, request, session, abort, has_request_context
from markupsafe import Markup

import config
from database import get_db, now_str


# ---------------------------------------------------------------- CSRF
def get_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def csrf_field():
    """Hidden input to put inside every POST form."""
    return Markup(f'<input type="hidden" name="csrf_token" value="{get_csrf_token()}">')


def _check_csrf():
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
        expected = session.get("csrf_token", "")
        if not expected or not hmac.compare_digest(str(sent), str(expected)):
            abort(400, description="Security check failed. Reload the page and try again.")


# ---------------------------------------------------------------- headers
def _build_csp(nonce):
    return "; ".join([
        "default-src 'self'",
        f"script-src 'self' 'nonce-{nonce}' https://cdn.jsdelivr.net",
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net",
        "font-src 'self' https://cdn.jsdelivr.net data:",
        "img-src 'self' data:",
        "connect-src 'self'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",
    ])


def init_security(app):
    """Attach CSRF checking, security headers and template helpers to the Flask app."""
    app.config.update(
        SESSION_COOKIE_NAME="sl_session",
        SESSION_COOKIE_HTTPONLY=True,          # JavaScript cannot read the cookie
        SESSION_COOKIE_SAMESITE="Lax",         # not sent with cross-site POST requests
        SESSION_COOKIE_SECURE=config.PRODUCTION,
        PERMANENT_SESSION_LIFETIME=config.SESSION_HOURS * 3600,
        MAX_CONTENT_LENGTH=20 * 1024 * 1024,   # reject bodies larger than 20 MB (resumes still checked at 1 MB)
    )

    @app.before_request
    def _before():
        g.csp_nonce = secrets.token_urlsafe(16)
        _check_csrf()

    @app.after_request
    def _after(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "same-origin"
        resp.headers["Permissions-Policy"] = "microphone=(self), camera=(self), geolocation=()"
        resp.headers["Content-Security-Policy"] = _build_csp(g.get("csp_nonce", ""))
        if config.PRODUCTION:
            resp.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        if not request.path.startswith("/static"):
            resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.context_processor
    def _helpers():
        return {"csrf_field": csrf_field, "csp_nonce": g.get("csp_nonce", "")}


# ---------------------------------------------------------------- client info
def client_ip():
    return request.remote_addr or "unknown" if has_request_context() else "cli"


# ---------------------------------------------------------------- login rate limiting
def login_lock_minutes(email):
    """Minutes the login is locked for this e-mail or this IP address (0 = not locked)."""
    since = time.time() - config.LOCKOUT_MINUTES * 60
    ip = client_ip()
    db = get_db()
    by_email = db.execute("SELECT COUNT(*), MAX(ts) FROM login_attempts WHERE success = 0 AND ts > ? AND email = ?",
                          (since, email)).fetchone()
    by_ip = db.execute("SELECT COUNT(*), MAX(ts) FROM login_attempts WHERE success = 0 AND ts > ? AND ip = ?",
                       (since, ip)).fetchone()
    db.close()
    latest = 0
    if by_email[0] >= config.MAX_LOGIN_FAILURES:
        latest = max(latest, by_email[1])
    if by_ip[0] >= config.MAX_LOGIN_FAILURES * 4:
        latest = max(latest, by_ip[1])
    if not latest:
        return 0
    remaining = latest + config.LOCKOUT_MINUTES * 60 - time.time()
    return max(0, math.ceil(remaining / 60))


def record_login(email, success):
    db = get_db()
    db.execute("INSERT INTO login_attempts (email, ip, success, ts) VALUES (?,?,?,?)",
               (email, client_ip(), 1 if success else 0, time.time()))
    if success:                                   # a good login clears the failure counter
        db.execute("DELETE FROM login_attempts WHERE email = ? AND success = 0", (email,))
    db.execute("DELETE FROM login_attempts WHERE ts < ?", (time.time() - 86400,))   # keep one day only
    db.commit()
    db.close()


# ---------------------------------------------------------------- audit log
def audit(action, details="", user_id=None, user_name=None, role=None):
    """Write one row to the audit log (who did what, when, from which IP)."""
    if has_request_context():
        user_id = user_id if user_id is not None else session.get("user_id")
        user_name = user_name or session.get("name")
        role = role or session.get("role")
    db = get_db()
    db.execute("INSERT INTO audit_log (ts, user_id, user_name, role, action, details, ip) VALUES (?,?,?,?,?,?,?)",
               (now_str(), user_id, user_name, role, action, str(details)[:300], client_ip()))
    db.commit()
    db.close()


# ---------------------------------------------------------------- input validation
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
NAME_RE = re.compile(r"^[\w .'\-]{2,60}$", re.UNICODE)
TOPIC_RE = re.compile(r"^\w[\w \-+#.,()'&/:]{1,59}$", re.UNICODE)
CONTROL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


def valid_email(value):
    return len(value) <= 120 and bool(EMAIL_RE.match(value))


def valid_name(value):
    return bool(NAME_RE.match(value))


def password_problem(value):
    """Return a message if the password is too weak, otherwise None."""
    if len(value) < 8:
        return "Password must have at least 8 characters."
    if len(value) > 128:
        return "Password is too long."
    if not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
        return "Password must contain at least one letter and one number."
    return None


def clean_topic(value):
    """A topic or concept name: letters, numbers, spaces and a few symbols, 2-60 characters."""
    value = " ".join(CONTROL_RE.sub("", value or "").split())
    return value if TOPIC_RE.match(value) else None


def clean_text(value, max_len=500):
    return CONTROL_RE.sub("", value or "").strip()[:max_len]
