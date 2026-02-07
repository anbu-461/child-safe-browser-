from flask import Flask, render_template, request, redirect
import sqlite3
from datetime import datetime
from time import time

app = Flask(__name__)

# ---------------- GLOBAL TIMER ----------------
child_start_time = None

# ---------------- DATABASE CONNECTION ----------------
def connect_db():
    return sqlite3.connect("database.db")

# ---------------- CREATE DATABASE ----------------
def create_db():
    con = connect_db()
    cur = con.cursor()

    cur.execute("CREATE TABLE IF NOT EXISTS parent(username TEXT, password TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS child(username TEXT, password TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS whitelist(site TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS blacklist(site TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS keywords(word TEXT)")

    # ✅ TIME LIMIT TABLE (FIX)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS time_limit(
            minutes INTEGER
        )
    """)

    # Activity logs
    cur.execute("""
        CREATE TABLE IF NOT EXISTS activity_logs(
            user_type TEXT,
            username TEXT,
            activity TEXT,
            time TEXT
        )
    """)

    # Default users
    cur.execute("INSERT OR IGNORE INTO parent VALUES('parent', '1234')")
    cur.execute("INSERT OR IGNORE INTO child VALUES('child', '1234')")

    # Default time limit (60 minutes)
    cur.execute("INSERT OR IGNORE INTO time_limit VALUES(60)")

    con.commit()
    con.close()

create_db()

# ---------------- PARENT LOGIN ----------------
@app.route("/", methods=["GET", "POST"])
def parent_login():
    if request.method == "POST":
        u = request.form["username"]
        p = request.form["password"]

        con = connect_db()
        cur = con.cursor()
        cur.execute("SELECT * FROM parent WHERE username=? AND password=?", (u, p))

        if cur.fetchone():
            cur.execute(
                "INSERT INTO activity_logs VALUES(?,?,?,?)",
                ("Parent", u, "Logged in", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            )
            con.commit()
            con.close()
            return redirect("/parent_dashboard")

        con.close()
    return render_template("parent_login.html")

# ---------------- PARENT DASHBOARD ----------------
@app.route("/parent_dashboard", methods=["GET", "POST"])
def parent_dashboard():
    con = connect_db()
    cur = con.cursor()

    if request.method == "POST":

        # Add allowed website
        if "site" in request.form:
            site = request.form["site"]
            cur.execute("INSERT INTO whitelist VALUES(?)", (site,))
            cur.execute(
                "INSERT INTO activity_logs VALUES(?,?,?,?)",
                ("Parent", "parent", f"Added site: {site}",
                 datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            )
            con.commit()

        # Set time limit
        if "minutes" in request.form:
            minutes = request.form["minutes"]
            cur.execute("DELETE FROM time_limit")
            cur.execute("INSERT INTO time_limit VALUES(?)", (minutes,))
            con.commit()

    # Fetch time limit safely
    cur.execute("SELECT minutes FROM time_limit")
    row = cur.fetchone()
    limit = row[0] if row else 60

    # Fetch logs
    cur.execute("SELECT * FROM activity_logs ORDER BY time DESC")
    logs = cur.fetchall()

    con.close()
    return render_template("parent_dashboard.html", logs=logs, limit=limit)

# ---------------- CHILD LOGIN ----------------
@app.route("/child_login", methods=["GET", "POST"])
def child_login():
    global child_start_time

    if request.method == "POST":
        u = request.form["username"]
        p = request.form["password"]

        con = connect_db()
        cur = con.cursor()
        cur.execute("SELECT * FROM child WHERE username=? AND password=?", (u, p))

        if cur.fetchone():
            child_start_time = time()  # start timer
            cur.execute(
                "INSERT INTO activity_logs VALUES(?,?,?,?)",
                ("Child", u, "Logged in",
                 datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            )
            con.commit()
            con.close()
            return redirect("/child_browser")

        con.close()
    return render_template("child_login.html")

# ---------------- CHILD SAFE BROWSER ----------------
@app.route("/child_browser", methods=["GET", "POST"])
def child_browser():
    global child_start_time

    con = connect_db()
    cur = con.cursor()

    if request.method == "POST":
        url = request.form["url"]

        cur.execute("SELECT site FROM whitelist WHERE site=?", (url,))
        allowed = cur.fetchone()

        if allowed:
            con.close()
            return redirect(url)   # ✅ OPEN WEBSITE DIRECTLY
        else:
            message = "❌ Website Blocked"
            con.close()
            return render_template("child_browser.html", message=message)

    con.close()
    return render_template("child_browser.html")
# ---------------- RUN APP ----------------
if __name__ == "__main__":
        app.run(host="0.0.0.0", port=5000, debug=True)
