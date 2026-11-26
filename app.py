import csv
import hmac
import io
import os
import re
from datetime import datetime, timezone
from functools import wraps
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import psycopg
from psycopg.rows import dict_row
from flask import (
    Flask,
    Response,
    abort,
    jsonify,
    make_response,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    static_folder=os.path.join(BASE_DIR, "static"),
    static_url_path="/static",
    template_folder=os.path.join(BASE_DIR, "templates"),
)

is_production = bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV") == "production")

app.config.update(
    SECRET_KEY=os.environ.get("FLASK_SECRET_KEY"),
    SESSION_COOKIE_NAME="kairenz_dev_session",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=is_production,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=60 * 60 * 8,
    MAX_CONTENT_LENGTH=32 * 1024,
)

EMAIL_RE = re.compile(r"^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+$")
_table_initialized = False


def normalize_database_url(raw_url: str) -> str:
    """Ensure Neon/Postgres URL works cleanly with psycopg3 and SSL."""
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    parsed = urlparse(url)
    query_params = dict(parse_qsl(parsed.query, keep_blank_values=True))
    query_params.setdefault("sslmode", "require")
    new_query = urlencode(query_params)
    return urlunparse(parsed._replace(query=new_query))


def get_db_connection():
    raw_url = (
        os.environ.get("DATABASE_URL")
        or os.environ.get("POSTGRES_URL")
        or os.environ.get("NEON_DATABASE_URL")
    )
    if not raw_url:
        raise RuntimeError("Missing DATABASE_URL environment variable.")
    db_url = normalize_database_url(raw_url)
    return psycopg.connect(db_url, row_factory=dict_row, connect_timeout=10, autocommit=True)


def ensure_tables(force: bool = False):
    global _table_initialized
    if _table_initialized and not force:
        return
    with get_db_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS kairenz_visitors (
                id BIGSERIAL PRIMARY KEY,
                email VARCHAR(254) NOT NULL,
                consent BOOLEAN NOT NULL DEFAULT TRUE,
                user_agent VARCHAR(300),
                visited_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_kairenz_visitors_visited_at
            ON kairenz_visitors (visited_at DESC);
        """)
    _table_initialized = True


def json_error(message: str, status: int):
    return jsonify(success=False, message=message), status


def check_secret_configured():
    if not app.config.get("SECRET_KEY"):
        return json_error(
            "Server configuration incomplete: set FLASK_SECRET_KEY in Vercel Environment Variables.",
            503,
        )
    return None


def developer_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not app.config.get("SECRET_KEY"):
            return redirect("/?setup=missing-secret")
        if not session.get("developer_logged_in"):
            return redirect("/?developer-login=required")
        return view(*args, **kwargs)

    return wrapped


@app.after_request
def apply_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/health")
def health():
    checks = {
        "backend": "online",
        "secret_key": bool(app.config.get("SECRET_KEY")),
        "developer_credentials": bool(
            os.environ.get("DEVELOPER_USERNAME") and os.environ.get("DEVELOPER_PASSWORD")
        ),
        "database": "unknown",
    }
    try:
        ensure_tables(force=True)
        checks["database"] = "connected"
        ok = checks["secret_key"] and checks["developer_credentials"]
        status = 200 if ok else 206
        return jsonify(
            ok=ok,
            message="All systems ready." if ok else "Database connected, but some env vars are missing.",
            checks=checks,
        ), status
    except Exception as exc:
        app.logger.exception("Health check failed")
        checks["database"] = "error"
        return jsonify(
            ok=False,
            message=f"Database connection failed: {str(exc)}",
            checks=checks,
        ), 503


@app.post("/api/visitor-access")
def visitor_access():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    consent = data.get("consent") is True

    if not consent:
        return json_error("Please check the consent box before continuing.", 400)
    if not email or len(email) > 254 or not EMAIL_RE.fullmatch(email):
        return json_error("Please enter a valid email address.", 400)

    user_agent = (request.headers.get("User-Agent") or "")[:295]

    try:
        ensure_tables()
        with get_db_connection() as conn:
            conn.execute(
                """
                INSERT INTO kairenz_visitors (email, consent, user_agent, visited_at)
                VALUES (%s, %s, %s, %s)
                """,
                (email, True, user_agent, datetime.now(timezone.utc)),
            )
        return jsonify(success=True, message="Access granted. Welcome to Kairenz!")
    except Exception:
        app.logger.exception("Failed to save visitor email")
        return json_error(
            "Could not connect to the database. Verify DATABASE_URL in Vercel Environment Variables.",
            503,
        )


@app.post("/api/login")
def developer_login():
    secret_err = check_secret_configured()
    if secret_err:
        return secret_err

    expected_user = os.environ.get("DEVELOPER_USERNAME", "").strip()
    expected_pass = os.environ.get("DEVELOPER_PASSWORD", "")

    if not expected_user or not expected_pass:
        return json_error(
            "Developer login is not configured. Set DEVELOPER_USERNAME and DEVELOPER_PASSWORD in Vercel.",
            503,
        )

    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))

    user_ok = hmac.compare_digest(username.encode("utf-8"), expected_user.encode("utf-8"))
    pass_ok = hmac.compare_digest(password.encode("utf-8"), expected_pass.encode("utf-8"))

    if not (user_ok and pass_ok):
        return json_error("Invalid developer username or password.", 401)

    session.clear()
    session["developer_logged_in"] = True
    session.permanent = True
    return jsonify(success=True, redirect="/admin")


@app.get("/admin")
@developer_required
def admin_dashboard():
    try:
        ensure_tables()
        with get_db_connection() as conn:
            stats = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_visits,
                    COUNT(DISTINCT email) AS unique_emails
                FROM kairenz_visitors
                """
            ).fetchone()
            visitors = conn.execute(
                """
                SELECT id, email, visited_at
                FROM kairenz_visitors
                ORDER BY visited_at DESC
                LIMIT 250
                """
            ).fetchall()
    except Exception:
        app.logger.exception("Admin dashboard query failed")
        return render_template(
            "admin.html",
            db_error="Database connection failed. Please check DATABASE_URL in Vercel.",
            total_visits=0,
            unique_emails=0,
            visitors=[],
        ), 503

    formatted_visitors = [
        {
            "id": row["id"],
            "email": row["email"],
            "visited_at": row["visited_at"].astimezone(timezone.utc).strftime("%b %d, %Y • %H:%M UTC"),
        }
        for row in visitors
    ]

    return render_template(
        "admin.html",
        db_error=None,
        total_visits=stats["total_visits"] or 0,
        unique_emails=stats["unique_emails"] or 0,
        visitors=formatted_visitors,
    )


@app.get("/admin/export.csv")
@developer_required
def export_visitors_csv():
    ensure_tables()
    with get_db_connection() as conn:
        rows = conn.execute(
            "SELECT id, email, consent, visited_at FROM kairenz_visitors ORDER BY visited_at DESC"
        ).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Email", "Consent", "Visited At (UTC)"])
    for r in rows:
        writer.writerow([
            r["id"],
            r["email"],
            r["consent"],
            r["visited_at"].astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=kairenz_visitors.csv"},
    )


@app.post("/api/admin/delete/<int:visitor_id>")
@developer_required
def delete_visitor(visitor_id: int):
    ensure_tables()
    with get_db_connection() as conn:
        conn.execute("DELETE FROM kairenz_visitors WHERE id = %s", (visitor_id,))
    return redirect("/admin")


@app.post("/api/logout")
def logout():
    session.clear()
    response = make_response(redirect("/"))
    response.delete_cookie(
        app.config["SESSION_COOKIE_NAME"],
        path="/",
        secure=is_production,
        httponly=True,
        samesite="Lax",
    )
    return response


@app.errorhandler(404)
def not_found(_error):
    return render_template("index.html"), 404
