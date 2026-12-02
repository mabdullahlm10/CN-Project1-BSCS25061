import os, socket, datetime
from functools import wraps
import bcrypt, jwt, pymysql
from flask import Flask, jsonify, request, g
from dotenv import load_dotenv

load_dotenv()  # reads the secrets from .env

app = Flask(__name__)

LAB_IP = os.environ.get("LAB_IP", "unknown")
JWT_SECRET = os.environ["JWT_SECRET"]


# ---------- helpers ----------

# open a connection to MySQL on 127.0.0.1 (TCP)
def get_db():
    return pymysql.connect(
        host=os.environ["DB_HOST"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )

# every response has the same JSON shape
def ok(data, status=200):
    return jsonify({"success": True, "data": data}), status

def err(message, status):
    return jsonify({"success": False, "error": message}), status


# ---------- JWT ----------

# create a signed token that expires in 30 minutes
def make_token(user):
    payload = {
        "sub": str(user["id"]),
        "username": user["username"],
        "role": user["role"],
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=30),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

# put the token in a cookie the browser's JavaScript cannot read
def set_token_cookie(resp, token):
    resp.set_cookie("token", token, httponly=True, secure=True,
                    samesite="Strict", max_age=1800, path="/")

# decorator: route needs a valid token, otherwise 401
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        token = request.cookies.get("token")
        if not token:
            return err("not logged in", 401)
        try:
            g.user = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        except jwt.InvalidTokenError:
            return err("invalid or expired token", 401)
        return f(*args, **kwargs)
    return wrapper

# decorator: route needs role admin, otherwise 403
def admin_required(f):
    @wraps(f)
    @login_required
    def wrapper(*args, **kwargs):
        if g.user["role"] != "admin":
            return err("admin only", 403)
        return f(*args, **kwargs)
    return wrapper


# ---------- routes ----------

@app.get("/api/v1/health")
def health():
    try:
        db = get_db()
        db.close()
        db_ok = True
    except Exception:
        db_ok = False
    return ok({"hostname": socket.gethostname(), "ip": LAB_IP, "database": db_ok})


@app.post("/api/v1/auth/register")
def register():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    if not (3 <= len(username) <= 50) or len(password) < 8:
        return err("username must be 3-50 chars and password at least 8 chars", 400)

    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("SELECT id FROM users WHERE username = %s", (username,))
            if cur.fetchone():
                return err("username already taken", 400)
            cur.execute("INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                        (username, hashed))
    finally:
        db.close()
    return ok({"username": username}, 201)


@app.post("/api/v1/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", ""))
    password = str(data.get("password", ""))

    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE username = %s", (username,))
            user = cur.fetchone()
    finally:
        db.close()

    if not user or not bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
        return err("wrong username or password", 401)

    resp, status = ok({"username": user["username"], "role": user["role"]})
    set_token_cookie(resp, make_token(user))
    return resp, status


@app.post("/api/v1/auth/logout")
def logout():
    resp, status = ok({"message": "logged out"})
    resp.delete_cookie("token", path="/")
    return resp, status


# the frontend can't read the HttpOnly cookie, so it asks who is logged in
@app.get("/api/v1/auth/me")
@login_required
def me():
    return ok({"id": g.user["sub"], "username": g.user["username"], "role": g.user["role"]})


@app.put("/api/v1/auth/password")
@login_required
def change_password():
    data = request.get_json(silent=True) or {}
    old = str(data.get("old_password", ""))
    new = str(data.get("new_password", ""))
    if len(new) < 8:
        return err("new password must be at least 8 chars", 400)

    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("SELECT password_hash FROM users WHERE id = %s", (g.user["sub"],))
            row = cur.fetchone()
            if not row or not bcrypt.checkpw(old.encode(), row["password_hash"].encode()):
                return err("old password is wrong", 401)
            new_hash = bcrypt.hashpw(new.encode(), bcrypt.gensalt()).decode()
            cur.execute("UPDATE users SET password_hash = %s WHERE id = %s",
                        (new_hash, g.user["sub"]))
    finally:
        db.close()
    return ok({"message": "password changed"})


# JSON errors instead of HTML pages
@app.errorhandler(404)
def not_found(e):
    return err("not found", 404)

@app.errorhandler(500)
def server_error(e):
    return err("internal server error", 500)


# ---------- encryption (AES-256-GCM) ----------
import base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

AES_KEY = base64.b64decode(os.environ["ENC_KEY"])  # 32 bytes = AES-256

def encrypt(text):
    nonce = os.urandom(12)  # a new random nonce every time
    ct = AESGCM(AES_KEY).encrypt(nonce, text.encode(), None)
    return base64.b64encode(nonce + ct).decode()  # store nonce + ciphertext together

def decrypt(stored):
    raw = base64.b64decode(stored)
    return AESGCM(AES_KEY).decrypt(raw[:12], raw[12:], None).decode()


# ---------- applications (the form) ----------
SOCIETIES = ["Tech", "Debating", "Sports", "Arts", "Music"]

def row_to_json(r):
    return {"id": r["id"], "full_name": r["full_name"], "roll_number": r["roll_number"],
            "society": r["society"], "phone": decrypt(r["phone_encrypted"]),
            "created_at": str(r["created_at"])}

@app.get("/api/v1/applications")
@login_required
def list_applications():
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("SELECT * FROM applications ORDER BY id DESC")
            rows = cur.fetchall()
    finally:
        db.close()
    return ok([row_to_json(r) for r in rows])

@app.post("/api/v1/applications")
@login_required
def create_application():
    data = request.get_json(silent=True) or {}
    full_name = str(data.get("full_name", "")).strip()
    roll = str(data.get("roll_number", "")).strip()
    society = str(data.get("society", "")).strip()
    phone = str(data.get("phone", "")).strip()

    if not full_name or len(full_name) > 100:
        return err("full_name is required (max 100 chars)", 400)
    if not roll or len(roll) > 20:
        return err("roll_number is required (max 20 chars)", 400)
    if society not in SOCIETIES:
        return err("society must be one of: " + ", ".join(SOCIETIES), 400)
    if not phone.isdigit() or not (10 <= len(phone) <= 15):
        return err("phone must be 10-15 digits", 400)

    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("INSERT INTO applications (user_id, full_name, roll_number, society, phone_encrypted) "
                        "VALUES (%s, %s, %s, %s, %s)",
                        (g.user["sub"], full_name, roll, society, encrypt(phone)))
            new_id = cur.lastrowid
    finally:
        db.close()
    return ok({"id": new_id}, 201)

@app.delete("/api/v1/applications/<int:app_id>")
@admin_required
def delete_application(app_id):
    db = get_db()
    try:
        with db.cursor() as cur:
            n = cur.execute("DELETE FROM applications WHERE id = %s", (app_id,))
    finally:
        db.close()
    if n == 0:
        return err("application not found", 404)
    return ok({"deleted": app_id})
