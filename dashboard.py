"""
dashboard.py

A small local Flask dashboard that ties the pipeline together:

  jobs/*.txt (from job_search.py)
        |
        v
  [Tailor button] --> requirement_extractor.py + tailor_engine.py + render_cv.py
        |
        v
  applications.db (SQLite) tracks each application + applied/not-applied status
        |
        v
  Tailored PDF served for download/review

Run with:
    python dashboard.py

Then open http://127.0.0.1:5000 in your browser.
"""

import json
import os
import sqlite3
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, send_from_directory

from requirement_extractor import extract_requirements
from tailor_engine import tailor_cv
from render_cv import render_cv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JOBS_DIR = os.path.join(BASE_DIR, "jobs")
GENERATED_DIR = os.path.join(BASE_DIR, "generated")
CV_DATA_PATH = os.path.join(BASE_DIR, "cv_data.json")
DB_PATH = os.path.join(BASE_DIR, "applications.db")

os.makedirs(JOBS_DIR, exist_ok=True)
os.makedirs(GENERATED_DIR, exist_ok=True)

app = Flask(__name__)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_file TEXT UNIQUE,
            company TEXT,
            title TEXT,
            status TEXT DEFAULT 'not_applied',
            match_notes TEXT,
            tailored_json TEXT,
            pdf_filename TEXT,
            created_at TEXT,
            applied_at TEXT
        )
    """)
    conn.commit()
    conn.close()


def already_processed_files():
    conn = get_db()
    rows = conn.execute("SELECT job_file FROM applications").fetchall()
    conn.close()
    return {row["job_file"] for row in rows}


@app.route("/")
def index():
    all_job_files = sorted(f for f in os.listdir(JOBS_DIR) if f.endswith(".txt"))
    processed = already_processed_files()
    unprocessed = [f for f in all_job_files if f not in processed]

    conn = get_db()
    applications = conn.execute(
        "SELECT * FROM applications ORDER BY created_at DESC"
    ).fetchall()
    conn.close()

    return render_template(
        "index.html",
        unprocessed=unprocessed,
        applications=applications,
    )


@app.route("/tailor/<path:job_file>", methods=["POST"])
def tailor(job_file):
    job_path = os.path.join(JOBS_DIR, job_file)
    if not os.path.isfile(job_path):
        return "Job file not found", 404

    with open(job_path, encoding="utf-8") as f:
        job_text = f.read()

    requirements = extract_requirements(job_text)
    tailored = tailor_cv(requirements)

    payload = {"requirements": requirements, "tailored": tailored}
    tailored_json_path = os.path.join(GENERATED_DIR, f"{job_file}.json")
    with open(tailored_json_path, "w") as f:
        json.dump(payload, f, indent=2)

    pdf_filename = f"{os.path.splitext(job_file)[0]}.pdf"
    pdf_path = os.path.join(GENERATED_DIR, pdf_filename)
    render_cv(tailored_json_path, CV_DATA_PATH, pdf_path)

    conn = get_db()
    conn.execute(
        """INSERT INTO applications
           (job_file, company, title, status, match_notes, tailored_json, pdf_filename, created_at)
           VALUES (?, ?, ?, 'not_applied', ?, ?, ?, ?)""",
        (
            job_file,
            requirements.get("company", "Unknown"),
            requirements.get("job_title", "Unknown"),
            tailored.get("match_notes", ""),
            json.dumps(payload),
            pdf_filename,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    conn.commit()
    conn.close()

    return redirect(url_for("index"))


@app.route("/application/<int:app_id>")
def view_application(app_id):
    conn = get_db()
    application = conn.execute(
        "SELECT * FROM applications WHERE id = ?", (app_id,)
    ).fetchone()
    conn.close()

    if application is None:
        return "Application not found", 404

    payload = json.loads(application["tailored_json"])
    return render_template("application.html", app=application, payload=payload)


@app.route("/application/<int:app_id>/status", methods=["POST"])
def update_status(app_id):
    new_status = request.form.get("status")
    if new_status not in ("applied", "not_applied"):
        return "Invalid status", 400

    conn = get_db()
    if new_status == "applied":
        conn.execute(
            "UPDATE applications SET status = ?, applied_at = ? WHERE id = ?",
            (new_status, datetime.now().isoformat(timespec="seconds"), app_id),
        )
    else:
        conn.execute(
            "UPDATE applications SET status = ?, applied_at = NULL WHERE id = ?",
            (new_status, app_id),
        )
    conn.commit()
    conn.close()

    return redirect(request.referrer or url_for("index"))


@app.route("/generated/<path:filename>")
def generated_file(filename):
    return send_from_directory(GENERATED_DIR, filename)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
