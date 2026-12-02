import os, base64, socket
import pymysql
from flask import Flask, jsonify
from dotenv import load_dotenv

load_dotenv()  # reads the secrets from .env

app = Flask(__name__)

LAB_IP = os.environ.get("LAB_IP", "unknown")

# open a connection to MySQL on 127.0.0.1 (TCP, as required)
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

# GET /api/v1/health -> which machine answered, and is the DB reachable?
@app.get("/api/v1/health")
def health():
    try:
        db = get_db()
        db.close()
        db_ok = True
    except Exception:
        db_ok = False
    return ok({"hostname": socket.gethostname(), "ip": LAB_IP, "database": db_ok})
