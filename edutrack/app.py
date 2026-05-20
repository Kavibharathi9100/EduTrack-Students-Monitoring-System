"""
EduTrack Analytics Platform
A professional Student Management & Assessment Analytics System.
Author: Senior Python Developer
Version: 2.0.0
"""

from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, session, flash
)
import sqlite3
import hashlib
import os
import re
from functools import wraps
from datetime import datetime

# ─────────────────────────────────────────────
#  App Configuration
# ─────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "edutrack-secret-2026-xK9mP#qL")
app.config["DB_PATH"] = os.path.join(os.path.dirname(__file__), "data", "edutrack.db")

# ─────────────────────────────────────────────
#  Database Helper
# ─────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(app.config["DB_PATH"])
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def validate_email(email: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email))


# ─────────────────────────────────────────────
#  Auth Decorators
# ─────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        if session.get("user_role") != "admin":
            return jsonify({"error": "Admin access required"}), 403
        return f(*args, **kwargs)
    return decorated


# ─────────────────────────────────────────────
#  Auth Routes
# ─────────────────────────────────────────────
@app.route("/")
def root():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    error = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not email or not password:
            error = "Email and password are required."
        else:
            db = get_db()
            user = db.execute(
                "SELECT * FROM users WHERE email = ? AND password_hash = ?",
                (email, hash_password(password))
            ).fetchone()
            db.close()
            if user:
                session["user_id"] = user["id"]
                session["user_name"] = user["full_name"]
                session["user_email"] = user["email"]
                session["user_role"] = user["role"]
                return redirect(url_for("dashboard"))
            error = "Invalid email or password."
    return render_template("login.html", error=error, page="login")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    error = None
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if not all([full_name, email, password, confirm]):
            error = "All fields are required."
        elif not validate_email(email):
            error = "Please enter a valid email address."
        elif len(password) < 8:
            error = "Password must be at least 8 characters."
        elif password != confirm:
            error = "Passwords do not match."
        else:
            db = get_db()
            existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            if existing:
                error = "An account with this email already exists."
                db.close()
            else:
                db.execute(
                    "INSERT INTO users(full_name, email, password_hash, role) VALUES(?,?,?,?)",
                    (full_name, email, hash_password(password), "user")
                )
                db.commit()
                user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
                db.close()
                session["user_id"] = user["id"]
                session["user_name"] = user["full_name"]
                session["user_email"] = user["email"]
                session["user_role"] = user["role"]
                return redirect(url_for("dashboard"))
    return render_template("login.html", error=error, page="signup")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ─────────────────────────────────────────────
#  Core Pages
# ─────────────────────────────────────────────
@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    stats = {
        "students":    db.execute("SELECT COUNT(*) FROM students").fetchone()[0],
        "colleges":    db.execute("SELECT COUNT(*) FROM colleges").fetchone()[0],
        "universities":db.execute("SELECT COUNT(*) FROM universities").fetchone()[0],
        "districts":   db.execute("SELECT COUNT(*) FROM districts").fetchone()[0],
        "courses":     db.execute("SELECT COUNT(*) FROM courses").fetchone()[0],
        "assessments": db.execute("SELECT COUNT(*) FROM assessments").fetchone()[0],
    }
    mark_stats = db.execute("""
        SELECT
            ROUND(AVG(external_mark),1) as avg_mark,
            MAX(external_mark) as max_mark,
            MIN(external_mark) as min_mark,
            SUM(CASE WHEN external_mark >= 75 THEN 1 ELSE 0 END) as passed,
            SUM(CASE WHEN external_mark < 75 AND external_mark IS NOT NULL THEN 1 ELSE 0 END) as failed
        FROM assessments WHERE external_mark IS NOT NULL
    """).fetchone()
    db.close()
    return render_template("dashboard.html", stats=stats, mark_stats=dict(mark_stats))


@app.route("/home")
@login_required
def home():
    return render_template("home.html")


@app.route("/students")
@login_required
def students():
    return render_template("students.html")


@app.route("/analytics")
@login_required
def analytics():
    return render_template("analytics.html")


@app.route("/reports")
@login_required
def reports():
    db = get_db()
    top_courses = db.execute("""
        SELECT co.name, COUNT(a.id) as total,
               ROUND(AVG(a.external_mark),1) as avg_mark,
               SUM(CASE WHEN a.completed='Yes' THEN 1 ELSE 0 END) as completed
        FROM assessments a JOIN courses co ON a.course_id=co.id
        WHERE a.external_mark IS NOT NULL
        GROUP BY co.name ORDER BY avg_mark DESC
    """).fetchall()
    top_districts = db.execute("""
        SELECT d.name, COUNT(DISTINCT s.id) as students,
               ROUND(AVG(a.external_mark),1) as avg_mark
        FROM students s
        JOIN colleges c ON s.college_id=c.id
        JOIN districts d ON c.district_id=d.id
        LEFT JOIN assessments a ON a.student_id=s.id
        GROUP BY d.name ORDER BY students DESC LIMIT 10
    """).fetchall()
    db.close()
    return render_template("reports.html",
                           top_courses=[dict(r) for r in top_courses],
                           top_districts=[dict(r) for r in top_districts])


@app.route("/admin")
@login_required
def admin():
    return render_template("admin.html")


# ─────────────────────────────────────────────
#  API — Filters / Lookups
# ─────────────────────────────────────────────
@app.route("/api/filters")
@login_required
def api_filters():
    db = get_db()
    return jsonify({
        "universities": [dict(r) for r in db.execute("SELECT id,name FROM universities ORDER BY name").fetchall()],
        "districts":    [dict(r) for r in db.execute("SELECT id,name FROM districts ORDER BY name").fetchall()],
        "semesters":    [dict(r) for r in db.execute("SELECT id,number FROM semesters ORDER BY number").fetchall()],
        "courses":      [dict(r) for r in db.execute("SELECT id,name FROM courses ORDER BY name").fetchall()],
        "branches":     [dict(r) for r in db.execute("SELECT id,name FROM branches ORDER BY name").fetchall()],
        "colleges":     [dict(r) for r in db.execute("SELECT id,name,code,type FROM colleges ORDER BY name").fetchall()],
        "college_types": [{"value": t} for t in ["Arts and Science", "Engineering", "Polytechnic"]],
    })


# ─────────────────────────────────────────────
#  API — Students
# ─────────────────────────────────────────────
@app.route("/api/students")
@login_required
def api_students():
    page       = max(1, int(request.args.get("page", 1)))
    per_page   = min(100, int(request.args.get("per_page", 10)))
    search     = request.args.get("search", "").strip()
    university = request.args.get("university", "").strip()
    district   = request.args.get("district", "").strip()
    semester   = request.args.get("semester", "").strip()
    col_type   = request.args.get("college_type", "").strip()
    college_id = request.args.get("college_id", "").strip()
    course_id  = request.args.get("course_id", "").strip()

    base = """
        SELECT s.id, s.portal_id, s.name, s.academic_year,
               c.name AS college_name, c.code AS college_code, c.type AS college_type,
               c.id AS college_id,
               u.name AS university_name,
               d.name AS district_name,
               b.name AS branch,
               sem.number AS semester,
               s.semester_id, s.branch_id
        FROM students s
        LEFT JOIN colleges   c   ON s.college_id  = c.id
        LEFT JOIN universities u  ON c.university_id = u.id
        LEFT JOIN districts   d   ON c.district_id  = d.id
        LEFT JOIN branches    b   ON s.branch_id    = b.id
        LEFT JOIN semesters   sem ON s.semester_id  = sem.id
    """
    where, params = [], []

    if search:
        where.append("(s.name LIKE ? OR s.portal_id LIKE ?)")
        params += [f"%{search}%", f"%{search}%"]
    if university:
        where.append("u.name = ?"); params.append(university)
    if district:
        where.append("d.name = ?"); params.append(district)
    if semester:
        where.append("sem.number = ?"); params.append(semester)
    if col_type:
        where.append("c.type LIKE ?"); params.append(f"%{col_type}%")
    if college_id:
        where.append("c.id = ?"); params.append(college_id)
    if course_id:
        where.append("""s.id IN (
            SELECT student_id FROM assessments WHERE course_id = ?)""")
        params.append(course_id)

    where_sql = ("WHERE " + " AND ".join(where)) if where else ""
    db = get_db()

    total = db.execute(
        f"SELECT COUNT(*) FROM ({base} {where_sql})", params
    ).fetchone()[0]

    rows = db.execute(
        f"{base} {where_sql} ORDER BY s.name LIMIT ? OFFSET ?",
        params + [per_page, (page - 1) * per_page]
    ).fetchall()
    db.close()

    # Build dynamic label for filter summary
    label = "All Students"
    if course_id:
        pass  # resolved client-side
    elif college_id:
        pass
    elif col_type:
        label = col_type
    elif district:
        label = district
    elif university:
        label = university

    return jsonify({
        "total": total, "page": page, "per_page": per_page,
        "pages": max(1, (total + per_page - 1) // per_page),
        "label": label,
        "data": [dict(r) for r in rows],
    })


@app.route("/api/students/<int:sid>")
@login_required
def api_student_detail(sid):
    db = get_db()
    student = db.execute("""
        SELECT s.*, c.name AS college_name, c.code AS college_code, c.type AS college_type,
               c.id AS college_id,
               u.name AS university_name, u.id AS university_id,
               d.name AS district_name,  d.id AS district_id,
               b.name AS branch,         b.id AS branch_id,
               sem.number AS semester,   sem.id AS semester_id
        FROM students s
        LEFT JOIN colleges   c   ON s.college_id  = c.id
        LEFT JOIN universities u  ON c.university_id = u.id
        LEFT JOIN districts   d   ON c.district_id  = d.id
        LEFT JOIN branches    b   ON s.branch_id    = b.id
        LEFT JOIN semesters   sem ON s.semester_id  = sem.id
        WHERE s.id = ?
    """, (sid,)).fetchone()

    if not student:
        db.close()
        return jsonify({"error": "Not found"}), 404

    assessments = db.execute("""
        SELECT a.*, co.name AS course_name, sem.number AS semester_number
        FROM assessments a
        LEFT JOIN courses   co  ON a.course_id  = co.id
        LEFT JOIN semesters sem ON a.semester_id = sem.id
        WHERE a.student_id = ?
    """, (sid,)).fetchall()
    db.close()

    return jsonify({
        "student": dict(student),
        "assessments": [dict(a) for a in assessments],
    })


@app.route("/api/students", methods=["POST"])
@login_required
def api_add_student():
    d = request.json
    if not d.get("name") or not d.get("portal_id"):
        return jsonify({"error": "Name and Portal ID are required"}), 400
    db = get_db()
    try:
        db.execute(
            "INSERT INTO students(portal_id,name,college_id,branch_id,semester_id,academic_year) VALUES(?,?,?,?,?,?)",
            (d["portal_id"].strip(), d["name"].strip(),
             d.get("college_id") or None, d.get("branch_id") or None,
             d.get("semester_id") or None, d.get("academic_year", "2025-2026"))
        )
        db.commit()
        db.close()
        return jsonify({"success": True})
    except Exception as e:
        db.close()
        return jsonify({"error": str(e)}), 400


@app.route("/api/students/<int:sid>", methods=["PUT"])
@login_required
def api_update_student(sid):
    d = request.json
    db = get_db()
    db.execute(
        "UPDATE students SET portal_id=?,name=?,college_id=?,branch_id=?,semester_id=?,academic_year=? WHERE id=?",
        (d["portal_id"].strip(), d["name"].strip(),
         d.get("college_id") or None, d.get("branch_id") or None,
         d.get("semester_id") or None, d.get("academic_year", "2025-2026"), sid)
    )
    db.commit(); db.close()
    return jsonify({"success": True})


@app.route("/api/students/<int:sid>", methods=["DELETE"])
@login_required
def api_delete_student(sid):
    db = get_db()
    db.execute("DELETE FROM assessments WHERE student_id=?", (sid,))
    db.execute("DELETE FROM students WHERE id=?", (sid,))
    db.commit(); db.close()
    return jsonify({"success": True})


# ─────────────────────────────────────────────
#  API — Assessments
# ─────────────────────────────────────────────
@app.route("/api/assessments")
@login_required
def api_assessments():
    page      = max(1, int(request.args.get("page", 1)))
    per_page  = min(100, int(request.args.get("per_page", 20)))
    search    = request.args.get("search", "").strip()
    course    = request.args.get("course", "").strip()
    semester  = request.args.get("semester", "").strip()
    col_type  = request.args.get("college_type", "").strip()
    college   = request.args.get("college", "").strip()
    district  = request.args.get("district", "").strip()

    base = """
        SELECT a.id, a.external_mark, a.enrolled, a.completed,
               a.in_progress, a.not_started, a.academic_year,
               s.name AS student_name, s.portal_id, s.id AS student_id,
               co.name AS course_name, co.id AS course_id,
               sem.number AS semester_number, sem.id AS semester_id,
               c.name AS college_name, c.type AS college_type, c.id AS college_id,
               d.name AS district_name
        FROM assessments a
        JOIN students   s   ON a.student_id  = s.id
        JOIN courses    co  ON a.course_id   = co.id
        LEFT JOIN semesters sem ON a.semester_id = sem.id
        LEFT JOIN colleges  c   ON s.college_id  = c.id
        LEFT JOIN districts d   ON c.district_id = d.id
    """
    where, params = [], []

    if search:
        where.append("(s.name LIKE ? OR s.portal_id LIKE ?)")
        params += [f"%{search}%", f"%{search}%"]
    if course:
        where.append("co.id = ?"); params.append(course)
    if semester:
        where.append("sem.number = ?"); params.append(semester)
    if col_type:
        where.append("c.type LIKE ?"); params.append(f"%{col_type}%")
    if college:
        where.append("c.id = ?"); params.append(college)
    if district:
        where.append("d.name = ?"); params.append(district)

    where_sql = ("WHERE " + " AND ".join(where)) if where else ""
    db = get_db()
    total = db.execute(f"SELECT COUNT(*) FROM ({base} {where_sql})", params).fetchone()[0]
    rows  = db.execute(
        f"{base} {where_sql} ORDER BY s.name LIMIT ? OFFSET ?",
        params + [per_page, (page - 1) * per_page]
    ).fetchall()
    db.close()

    return jsonify({
        "total": total, "page": page, "per_page": per_page,
        "pages": max(1, (total + per_page - 1) // per_page),
        "data": [dict(r) for r in rows],
    })


@app.route("/api/assessments", methods=["POST"])
@login_required
def api_add_assessment():
    d = request.json
    if not d.get("student_id") or not d.get("course_id"):
        return jsonify({"error": "Student and Course are required"}), 400
    db = get_db()
    db.execute(
        "INSERT INTO assessments(student_id,course_id,semester_id,external_mark,enrolled,completed,in_progress,not_started,academic_year) VALUES(?,?,?,?,?,?,?,?,?)",
        (d["student_id"], d["course_id"], d.get("semester_id") or None,
         d.get("external_mark") or None, d.get("enrolled","Yes"),
         d.get("completed","No"), d.get("in_progress","No"),
         d.get("not_started","No"), d.get("academic_year","2025-2026"))
    )
    db.commit(); db.close()
    return jsonify({"success": True})


@app.route("/api/assessments/<int:aid>", methods=["PUT"])
@login_required
def api_update_assessment(aid):
    d = request.json
    db = get_db()
    db.execute(
        "UPDATE assessments SET course_id=?,semester_id=?,external_mark=?,enrolled=?,completed=?,in_progress=?,not_started=?,academic_year=? WHERE id=?",
        (d["course_id"], d.get("semester_id") or None, d.get("external_mark") or None,
         d.get("enrolled","Yes"), d.get("completed","No"),
         d.get("in_progress","No"), d.get("not_started","No"),
         d.get("academic_year","2025-2026"), aid)
    )
    db.commit(); db.close()
    return jsonify({"success": True})


@app.route("/api/assessments/<int:aid>", methods=["DELETE"])
@login_required
def api_delete_assessment(aid):
    db = get_db()
    db.execute("DELETE FROM assessments WHERE id=?", (aid,))
    db.commit(); db.close()
    return jsonify({"success": True})


# ─────────────────────────────────────────────
#  API — Analytics
# ─────────────────────────────────────────────
@app.route("/api/analytics/summary")
@login_required
def api_analytics_summary():
    db = get_db()

    by_university = db.execute("""
        SELECT u.name, COUNT(DISTINCT s.id) AS count
        FROM students s JOIN colleges c ON s.college_id=c.id
        JOIN universities u ON c.university_id=u.id
        GROUP BY u.name ORDER BY count DESC
    """).fetchall()

    by_district = db.execute("""
        SELECT d.name, COUNT(DISTINCT s.id) AS count
        FROM students s JOIN colleges c ON s.college_id=c.id
        JOIN districts d ON c.district_id=d.id
        GROUP BY d.name ORDER BY count DESC
    """).fetchall()

    by_type = db.execute("""
        SELECT c.type AS name, COUNT(DISTINCT s.id) AS count
        FROM students s JOIN colleges c ON s.college_id=c.id
        GROUP BY c.type ORDER BY count DESC
    """).fetchall()

    by_semester = db.execute("""
        SELECT sem.number AS name, COUNT(DISTINCT s.id) AS count
        FROM students s JOIN semesters sem ON s.semester_id=sem.id
        GROUP BY sem.number ORDER BY sem.number
    """).fetchall()

    by_course = db.execute("""
        SELECT co.name, COUNT(a.id) AS count,
               ROUND(AVG(a.external_mark),1) AS avg_mark
        FROM assessments a JOIN courses co ON a.course_id=co.id
        WHERE a.external_mark IS NOT NULL
        GROUP BY co.name ORDER BY count DESC
    """).fetchall()

    mark_dist = db.execute("""
        SELECT
            SUM(CASE WHEN external_mark>=90 THEN 1 ELSE 0 END)    AS a_plus,
            SUM(CASE WHEN external_mark>=75 AND external_mark<90 THEN 1 ELSE 0 END) AS a_grade,
            SUM(CASE WHEN external_mark>=60 AND external_mark<75 THEN 1 ELSE 0 END) AS b_grade,
            SUM(CASE WHEN external_mark>=50 AND external_mark<60 THEN 1 ELSE 0 END) AS c_grade,
            SUM(CASE WHEN external_mark<50  AND external_mark IS NOT NULL THEN 1 ELSE 0 END) AS fail
        FROM assessments
    """).fetchone()

    db.close()
    return jsonify({
        "by_university": [dict(r) for r in by_university],
        "by_district":   [dict(r) for r in by_district],
        "by_type":       [dict(r) for r in by_type],
        "by_semester":   [dict(r) for r in by_semester],
        "by_course":     [dict(r) for r in by_course],
        "mark_distribution": dict(mark_dist),
    })


# ─────────────────────────────────────────────
#  API — Admin CRUD: Colleges
# ─────────────────────────────────────────────
@app.route("/api/admin/colleges")
@login_required
def api_colleges():
    page   = max(1, int(request.args.get("page", 1)))
    per_page = min(50, int(request.args.get("per_page", 20)))
    search = request.args.get("search", "").strip()
    base   = """
        SELECT c.id, c.name, c.code, c.type,
               u.name AS university_name, u.id AS university_id,
               d.name AS district_name,   d.id AS district_id
        FROM colleges c
        LEFT JOIN universities u ON c.university_id=u.id
        LEFT JOIN districts    d ON c.district_id=d.id
        WHERE 1=1
    """
    params = []
    if search:
        base += " AND (c.name LIKE ? OR c.code LIKE ?)"; params += [f"%{search}%"]*2
    db = get_db()
    total = db.execute(f"SELECT COUNT(*) FROM ({base})", params).fetchone()[0]
    rows  = db.execute(base + " ORDER BY c.name LIMIT ? OFFSET ?",
                       params + [per_page, (page-1)*per_page]).fetchall()
    db.close()
    return jsonify({"total": total, "page": page,
                    "pages": max(1,(total+per_page-1)//per_page),
                    "data": [dict(r) for r in rows]})


@app.route("/api/admin/colleges", methods=["POST"])
@login_required
def api_add_college():
    d = request.json
    if not d.get("name") or not d.get("code"):
        return jsonify({"error": "Name and Code required"}), 400
    db = get_db()
    try:
        db.execute(
            "INSERT INTO colleges(name,code,type,university_id,district_id) VALUES(?,?,?,?,?)",
            (d["name"].strip(), d["code"].strip(), d.get("type",""),
             d.get("university_id") or None, d.get("district_id") or None)
        )
        db.commit(); db.close()
        return jsonify({"success": True})
    except Exception as e:
        db.close()
        return jsonify({"error": str(e)}), 400


@app.route("/api/admin/colleges/<int:cid>", methods=["PUT"])
@login_required
def api_update_college(cid):
    d = request.json
    db = get_db()
    db.execute(
        "UPDATE colleges SET name=?,code=?,type=?,university_id=?,district_id=? WHERE id=?",
        (d["name"].strip(), d["code"].strip(), d.get("type",""),
         d.get("university_id") or None, d.get("district_id") or None, cid)
    )
    db.commit(); db.close()
    return jsonify({"success": True})


@app.route("/api/admin/colleges/<int:cid>", methods=["DELETE"])
@login_required
def api_delete_college(cid):
    db = get_db(); db.execute("DELETE FROM colleges WHERE id=?", (cid,))
    db.commit(); db.close()
    return jsonify({"success": True})


# ─────────────────────────────────────────────
#  API — Admin CRUD: Generic (Universities / Districts / Courses / Semesters)
# ─────────────────────────────────────────────
ENTITY_CONFIG = {
    "universities": ("universities", "name", "University"),
    "districts":    ("districts",    "name", "District"),
    "courses":      ("courses",      "name", "Course"),
    "semesters":    ("semesters",    "number", "Semester"),
}


@app.route("/api/admin/<entity>")
@login_required
def api_list_entity(entity):
    if entity not in ENTITY_CONFIG:
        return jsonify({"error": "Unknown entity"}), 404
    table, field, _ = ENTITY_CONFIG[entity]
    db = get_db()
    rows = db.execute(f"SELECT * FROM {table} ORDER BY {field}").fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/admin/<entity>", methods=["POST"])
@login_required
def api_add_entity(entity):
    if entity not in ENTITY_CONFIG:
        return jsonify({"error": "Unknown entity"}), 404
    table, field, label = ENTITY_CONFIG[entity]
    d = request.json
    value = (d.get("name") or d.get("number") or "").strip()
    if not value:
        return jsonify({"error": f"{label} value is required"}), 400
    db = get_db()
    try:
        db.execute(f"INSERT INTO {table}({field}) VALUES(?)", (value,))
        db.commit(); db.close()
        return jsonify({"success": True})
    except Exception as e:
        db.close()
        return jsonify({"error": str(e)}), 400


@app.route("/api/admin/<entity>/<int:eid>", methods=["PUT"])
@login_required
def api_update_entity(entity, eid):
    if entity not in ENTITY_CONFIG:
        return jsonify({"error": "Unknown entity"}), 404
    table, field, _ = ENTITY_CONFIG[entity]
    d = request.json
    value = (d.get("name") or d.get("number") or "").strip()
    db = get_db()
    db.execute(f"UPDATE {table} SET {field}=? WHERE id=?", (value, eid))
    db.commit(); db.close()
    return jsonify({"success": True})


@app.route("/api/admin/<entity>/<int:eid>", methods=["DELETE"])
@login_required
def api_delete_entity(entity, eid):
    if entity not in ENTITY_CONFIG:
        return jsonify({"error": "Unknown entity"}), 404
    table, _, _ = ENTITY_CONFIG[entity]
    db = get_db()
    db.execute(f"DELETE FROM {table} WHERE id=?", (eid,))
    db.commit(); db.close()
    return jsonify({"success": True})


# ─────────────────────────────────────────────
#  API — User management
# ─────────────────────────────────────────────
@app.route("/api/users")
@login_required
def api_users():
    db = get_db()
    rows = db.execute(
        "SELECT id, full_name, email, role, created_at FROM users ORDER BY created_at DESC"
    ).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])


# ─────────────────────────────────────────────
#  Error Handlers
# ─────────────────────────────────────────────
@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


@app.errorhandler(500)
def server_error(e):
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5050, host="0.0.0.0")
