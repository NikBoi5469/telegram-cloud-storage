from flask import Flask, render_template, request, redirect, session, send_file
import sqlite3, os
from werkzeug.security import generate_password_hash, check_password_hash
from telegram import Bot

# ---------------- CONFIG ----------------
app = Flask(__name__)
app.secret_key = "supersecretkey"

DB_NAME = "database.db"
BOT_TOKEN = "8502479976:AAGqCAsJYicUa9vwr0CFWphjZ3punxSv6AY"
CHANNEL_ID = -1003688088902

bot = Bot(token=BOT_TOKEN)

# ---------------- DATABASE ----------------
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # Users table
    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
    """)

    # Files table
    c.execute("""
    CREATE TABLE IF NOT EXISTS files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        file_name TEXT,
        telegram_file_id TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()

def get_db():
    return sqlite3.connect(DB_NAME)

# ---------------- ROUTES ----------------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        db = get_db()
        c = db.cursor()
        c.execute("SELECT id, password FROM users WHERE username=?", (username,))
        user = c.fetchone()
        db.close()

        if user and check_password_hash(user[1], password):
            session["user_id"] = user[0]
            return redirect("/dashboard")

    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])

        db = get_db()
        c = db.cursor()
        c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        db.commit()
        db.close()

        return redirect("/")

    return render_template("register.html")

@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "user_id" not in session:
        return redirect("/")

    if request.method == "POST":
        file = request.files["file"]
        os.makedirs("uploads", exist_ok=True)
        file_path = os.path.join("uploads", file.filename)
        file.save(file_path)

        # Upload to Telegram
        with open(file_path, "rb") as f:
            msg = bot.send_document(chat_id=CHANNEL_ID, document=f, filename=file.filename)
            telegram_file_id = msg.document.file_id

        # Save to DB
        db = get_db()
        c = db.cursor()
        c.execute("INSERT INTO files (user_id, file_name, telegram_file_id) VALUES (?, ?, ?)",
                  (session["user_id"], file.filename, telegram_file_id))
        db.commit()
        db.close()

        os.remove(file_path)

    # Fetch files for this user
    db = get_db()
    c = db.cursor()
    c.execute("SELECT file_name, telegram_file_id FROM files WHERE user_id=?", (session["user_id"],))
    files = c.fetchall()
    db.close()

    return render_template("dashboard.html", files=files)

@app.route("/download/<file_id>/<file_name>")
def download(file_id, file_name):
    if "user_id" not in session:
        return redirect("/")

    # Get file from Telegram
    tg_file = bot.get_file(file_id)
    os.makedirs("downloads", exist_ok=True)
    temp_path = os.path.join("downloads", file_name)
    tg_file.download(custom_path=temp_path)

    return send_file(temp_path, as_attachment=True)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)
