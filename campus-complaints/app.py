import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = "campus_secret_key_change_me"
DB_NAME = "complaints.db"

# Simple hardcoded admin credentials as allowed by the brief
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "123"


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            category TEXT NOT NULL,
            subject TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending',
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


# Initialize database table on startup (creates complaints.db automatically)
init_db()


@app.route("/", methods=["GET"])
def index():
    search_id = request.args.get("search_id", "").strip()
    conn = get_db()

    if search_id:
        if search_id.isdigit():
            complaints = conn.execute(
                "SELECT * FROM complaints WHERE id = ?", (int(search_id),)
            ).fetchall()
        else:
            complaints = []
            flash("Please enter a valid numeric Complaint ID.", "error")
    else:
        complaints = conn.execute(
            "SELECT * FROM complaints ORDER BY id DESC"
        ).fetchall()

    conn.close()
    return render_template("index.html", complaints=complaints, search_id=search_id)


@app.route("/submit", methods=["POST"])
def submit_complaint():
    student_name = request.form.get("student_name", "").strip()
    category = request.form.get("category", "").strip()
    subject = request.form.get("subject", "").strip()
    description = request.form.get("description", "").strip()

    if not (student_name and category and subject and description):
        flash("All fields are required.", "error")
        return redirect(url_for("index"))

    created_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO complaints (student_name, category, subject, description, status, created_at)
        VALUES (?, ?, ?, ?, 'Pending', ?)
        """,
        (student_name, category, subject, description, created_at),
    )
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()

    flash(f"Complaint submitted successfully! Your Tracking ID is #{new_id}.", "success")
    return redirect(url_for("index"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            return redirect(url_for("admin"))
        else:
            flash("Invalid username or password.", "error")

    return render_template("login.html")


@app.route("/admin", methods=["GET"])
def admin():
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))

    conn = get_db()
    complaints = conn.execute(
        "SELECT * FROM complaints ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return render_template("admin.html", complaints=complaints)


@app.route("/update_status/<int:complaint_id>", methods=["POST"])
def update_status(complaint_id):
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))

    new_status = request.form.get("status")
    if new_status in ("Pending", "In Progress", "Resolved"):
        conn = get_db()
        conn.execute(
            "UPDATE complaints SET status = ? WHERE id = ?",
            (new_status, complaint_id),
        )
        conn.commit()
        conn.close()
        flash(f"Complaint #{complaint_id} status updated to {new_status}.", "success")

    return redirect(url_for("admin"))


@app.route("/logout")
def logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)