"""Login and role checks (role-based access control). The role is read from the database on every request."""
from functools import wraps
from flask import session, redirect, url_for, flash, g, request

from database import get_db
from security import audit


def current_user():
    """The logged-in user (from the database), or None."""
    if "_user" in g:
        return g._user
    user = None
    uid = session.get("user_id")
    if uid:
        db = get_db()
        user = db.execute("SELECT id, name, email, role FROM users WHERE id = ?", (uid,)).fetchone()
        db.close()
        if user is None:                 # account was deleted
            session.clear()
    g._user = user
    return user


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user():
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


def role_required(role):
    """Only users with this role may open the page; every refusal is written to the audit log."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = current_user()
            if not user:
                flash("Please log in first.", "warning")
                return redirect(url_for("login"))
            if user["role"] != role:
                audit("access_denied", f"{user['role']} tried to open {request.path}")
                flash("You do not have permission to open that page.", "danger")
                return redirect(url_for("home"))
            return view(*args, **kwargs)
        return wrapper
    return decorator


student_required = role_required("student")
teacher_required = role_required("teacher")
