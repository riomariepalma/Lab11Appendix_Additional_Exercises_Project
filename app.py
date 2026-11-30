from datetime import date
from pathlib import Path
import sqlite3
import os

from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "school.db"
UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}

app = Flask(__name__)
app.secret_key = "replace-this-with-your-own-secret-key"
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024  # 3 MB
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            course TEXT NOT NULL,
            year_level INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_name TEXT NOT NULL UNIQUE,
            course_code TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            enrolled_on TEXT NOT NULL DEFAULT (DATE('now')),
            UNIQUE(student_id, course_id),
            FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
            FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            attendance_date TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('Present', 'Absent')),
            UNIQUE(student_id, attendance_date),
            FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            display_name TEXT NOT NULL,
            image_filename TEXT
        );
        """)

        student_count = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        if student_count == 0:
            students = [
                ("John Price", "BS CE", 4), ("Simon Riley", "BS ECE", 4),
                ("Joe Graves", "BS ME", 4), ("Kate Laswell", "BS CE", 3),
                ("Peter James Cruz", "BS ECE", 3), ("Mark Anthony Lee", "BS ME", 2),
                ("Joseph Dunn", "BS CE", 2), ("Alex Morgan", "BS ECE", 1),
                ("Taylor Reed", "BS ME", 1), ("Jordan Smith", "BS CE", 1)
            ]
            conn.executemany(
                "INSERT INTO students(full_name, course, year_level) VALUES (?, ?, ?)",
                students
            )

        course_count = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
        if course_count == 0:
            courses = [
                ("Database Management", "DB101"),
                ("Programming Fundamentals", "CS102"),
                ("Computer Networks", "CN201"),
                ("Engineering Mathematics", "EM202"),
                ("Web Development", "WD301")
            ]
            conn.executemany(
                "INSERT INTO courses(course_name, course_code) VALUES (?, ?)", courses
            )

        enrollment_count = conn.execute("SELECT COUNT(*) FROM enrollments").fetchone()[0]
        if enrollment_count == 0:
            conn.executemany(
                "INSERT INTO enrollments(student_id, course_id) VALUES (?, ?)",
                [(1,1),(1,2),(2,1),(2,3),(3,2),(3,4),(4,1),(4,5),
                 (5,2),(5,3),(6,4),(7,5),(8,1),(9,2),(10,3)]
            )

        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count == 0:
            conn.execute("INSERT INTO users(display_name) VALUES (?)", ("Demo Student",))


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def home():
    with get_db() as conn:
        student_total = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        course_total = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
        enrollment_total = conn.execute("SELECT COUNT(*) FROM enrollments").fetchone()[0]
        attendance_total = conn.execute("SELECT COUNT(*) FROM attendance").fetchone()[0]
    return render_template(
        "home.html", student_total=student_total, course_total=course_total,
        enrollment_total=enrollment_total, attendance_total=attendance_total
    )


@app.route("/enrollments", methods=["GET", "POST"])
def enrollments():
    with get_db() as conn:
        if request.method == "POST":
            student_id = request.form.get("student_id", type=int)
            course_id = request.form.get("course_id", type=int)
            if not student_id or not course_id:
                flash("Please select both a student and a course.", "error")
            else:
                try:
                    conn.execute(
                        "INSERT INTO enrollments(student_id, course_id) VALUES (?, ?)",
                        (student_id, course_id)
                    )
                    conn.commit()
                    flash("Enrollment added successfully.", "success")
                except sqlite3.IntegrityError:
                    flash("Duplicate enrollment: this student is already enrolled in that course.", "error")
            return redirect(url_for("enrollments"))

        students = conn.execute("SELECT * FROM students ORDER BY full_name").fetchall()
        courses = conn.execute("SELECT * FROM courses ORDER BY course_code").fetchall()
        records = conn.execute("""
            SELECT e.id, s.full_name, c.course_code, c.course_name, e.enrolled_on
            FROM enrollments e
            JOIN students s ON s.id = e.student_id
            JOIN courses c ON c.id = e.course_id
            ORDER BY s.full_name, c.course_code
        """).fetchall()
    return render_template("enrollments.html", students=students, courses=courses, records=records)


@app.route("/course/<int:course_id>")
def course_students(course_id):
    with get_db() as conn:
        course = conn.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
        if course is None:
            flash("Course not found.", "error")
            return redirect(url_for("enrollments"))
        students = conn.execute("""
            SELECT s.id, s.full_name, s.course, s.year_level
            FROM enrollments e JOIN students s ON s.id = e.student_id
            WHERE e.course_id = ? ORDER BY s.full_name
        """, (course_id,)).fetchall()
    return render_template("course_students.html", course=course, students=students)


@app.route("/attendance", methods=["GET", "POST"])
def attendance():
    today = date.today().isoformat()
    if request.method == "POST":
        student_id = request.form.get("student_id", type=int)
        attendance_date = request.form.get("attendance_date") or today
        status = request.form.get("status")
        if not student_id or status not in {"Present", "Absent"}:
            flash("Please provide a student and a valid attendance status.", "error")
        else:
            with get_db() as conn:
                conn.execute("""
                    INSERT INTO attendance(student_id, attendance_date, status)
                    VALUES (?, ?, ?)
                    ON CONFLICT(student_id, attendance_date)
                    DO UPDATE SET status = excluded.status
                """, (student_id, attendance_date, status))
                conn.commit()
            flash("Attendance saved. Existing records for the same student and date are updated.", "success")
        return redirect(url_for("attendance"))

    selected_student = request.args.get("student_id", type=int)
    selected_date = request.args.get("attendance_date", "")
    with get_db() as conn:
        students = conn.execute("SELECT * FROM students ORDER BY full_name").fetchall()
        sql = """
            SELECT a.id, s.full_name, a.attendance_date, a.status
            FROM attendance a JOIN students s ON s.id = a.student_id
            WHERE 1 = 1
        """
        params = []
        if selected_student:
            sql += " AND a.student_id = ?"
            params.append(selected_student)
        if selected_date:
            sql += " AND a.attendance_date = ?"
            params.append(selected_date)
        sql += " ORDER BY a.attendance_date DESC, s.full_name"
        records = conn.execute(sql, params).fetchall()
    return render_template(
        "attendance.html", students=students, records=records, today=today,
        selected_student=selected_student, selected_date=selected_date
    )


@app.route("/profile", methods=["GET", "POST"])
def profile():
    # A single demo profile is used so the project can be tested without a login system.
    with get_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE id = 1").fetchone()
        if request.method == "POST":
            display_name = request.form.get("display_name", "").strip()
            image = request.files.get("profile_image")
            if not display_name:
                flash("Display name cannot be empty.", "error")
                return redirect(url_for("profile"))

            image_filename = user["image_filename"]
            if image and image.filename:
                if not allowed_file(image.filename):
                    flash("Only JPG, JPEG, and PNG images are allowed.", "error")
                    return redirect(url_for("profile"))
                safe_name = secure_filename(image.filename)
                extension = safe_name.rsplit(".", 1)[1].lower()
                # Unique filename avoids overwriting another uploaded file.
                import uuid
                image_filename = f"profile_{uuid.uuid4().hex}.{extension}"
                image.save(UPLOAD_FOLDER / image_filename)

            conn.execute(
                "UPDATE users SET display_name = ?, image_filename = ? WHERE id = 1",
                (display_name, image_filename)
            )
            conn.commit()
            flash("Profile updated successfully.", "success")
            return redirect(url_for("profile"))
    return render_template("profile.html", user=user)


@app.errorhandler(413)
def file_too_large(_error):
    flash("The image is too large. Please upload an image under 3 MB.", "error")
    return redirect(url_for("profile"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
