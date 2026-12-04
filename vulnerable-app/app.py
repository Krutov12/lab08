import html
import os
import sqlite3

from flask import Flask, abort, request, session
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.serving import WSGIRequestHandler

class StripServer:
    def __init__(self, wsgi):
        self.wsgi = wsgi

    def __call__(self, environ, start_response):
        def start(status, headers, exc_info=None):
            headers = [(k, v) for k, v in headers if k.lower() != "server"]
            return start_response(status, headers, exc_info)

        return self.wsgi(environ, start)


app = Flask(__name__)
app.wsgi_app = StripServer(app.wsgi_app)
app.secret_key = os.environ.get("APP_SECRET_KEY") or os.urandom(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=False,
)

DB_PATH = os.environ.get("APP_DB_PATH", "app.db")


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            password_hash TEXT,
            role TEXT
        )
        """
    )
    admin_pw = os.environ.get("APP_ADMIN_PASSWORD")
    if admin_pw:
        cur.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            ("admin", generate_password_hash(admin_pw), "admin"),
        )
    conn.commit()
    conn.close()


@app.after_request
def security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; "
        "img-src 'self'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
    )
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    resp.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    resp.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    resp.headers["Cross-Origin-Embedder-Policy"] = "require-corp"
    resp.headers["Cache-Control"] = "no-store"
    resp.headers.pop("Server", None)
    return resp


@app.route("/")
def index():
    return """
    <h1>DAST Demo App</h1>
    <ul>
      <li><a href="/echo?msg=Hello">echo</a></li>
      <li><a href="/search">search</a></li>
      <li><a href="/login">login</a></li>
      <li><a href="/profile">profile</a></li>
      <li><a href="/admin">admin</a></li>
    </ul>
    """


@app.route("/echo")
def echo():
    msg = html.escape(request.args.get("msg", ""))
    return f"<h2>Echo</h2><p>Сообщение: {msg}</p><a href='/'>Назад</a>"


@app.route("/search", methods=["GET", "POST"])
def search():
    if request.method == "GET":
        return """
        <h2>Поиск пользователя</h2>
        <form method="post">
          <label>Username: <input type="text" name="username"></label>
          <button type="submit">Найти</button>
        </form>
        <a href="/">Назад</a>
        """
    username = request.form.get("username", "")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    rows = cur.execute(
        "SELECT id, username, role FROM users WHERE username = ?",
        (username,),
    ).fetchall()
    conn.close()
    items = "".join(
        f"<li>{html.escape(str(i))} – {html.escape(name)} ({html.escape(role)})</li>"
        for i, name, role in rows
    )
    body = items or "<p>Ничего не найдено</p>"
    return f"<h2>Поиск пользователя</h2><ul>{body}</ul><a href='/'>Назад</a>"


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return """
        <h2>Логин</h2>
        <form method="post">
          <label>Username: <input type="text" name="username"></label><br>
          <label>Password: <input type="password" name="password"></label><br>
          <button type="submit">Login</button>
        </form>
        <a href="/">Назад</a>
        """
    username = request.form.get("username", "")
    password = request.form.get("password", "")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    row = cur.execute(
        "SELECT username, password_hash, role FROM users WHERE username = ?",
        (username,),
    ).fetchone()
    conn.close()
    if row and check_password_hash(row[1], password):
        session["user"] = row[0]
        session["role"] = row[2]
        return f"<h2>Добро пожаловать, {html.escape(row[0])}</h2><a href='/'>На главную</a>"
    return "<h2>Неверные учетные данные</h2><a href='/login'>Попробовать снова</a>", 401


@app.route("/profile")
def profile():
    username = html.escape(session.get("user", "guest"))
    role = html.escape(session.get("role", "guest"))
    return (
        "<h2>Профиль пользователя</h2>"
        f"<p>Имя: {username}</p><p>Роль: {role}</p><a href='/'>Назад</a>"
    )


@app.route("/admin")
def admin():
    if session.get("role") != "admin":
        return "<h2>Доступ запрещён</h2><a href='/'>Назад</a>", 403
    return "<h2>Admin panel</h2><a href='/'>Назад</a>"


@app.route("/files/")
@app.route("/files/<path:subpath>")
def files(subpath=""):
    abort(404)


class QuietHandler(WSGIRequestHandler):
    def send_header(self, keyword, value):
        if keyword.lower() == "server":
            return
        super().send_header(keyword, value)


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=8080, debug=False, request_handler=QuietHandler)
