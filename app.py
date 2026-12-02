
import os
import uuid
import sqlite3
from pathlib import Path
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, abort, send_from_directory
)
from werkzeug.security import generate_password_hash, check_password_hash
from PIL import Image, UnidentifiedImageError

from config.config import Config
from database.db import get_db, init_db
from services.ai_agent import analyze_complaint


app = Flask(__name__)
app.config.from_object(Config)

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = BASE_DIR / "uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)

app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024

CATEGORIES = [
    "Road", "Water Supply", "Electricity", "Drainage",
    "Sanitation", "Waste Management", "Public Facilities", "Other"
]

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}

# Create database tables automatically
init_db()


# ---------------- LOGIN PROTECTION ----------------

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


def official_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        if session.get("role") != "official":
            abort(403)
        return function(*args, **kwargs)
    return wrapper


# ---------------- GLOBAL TEMPLATE DATA ----------------

@app.context_processor
def global_data():
    return {
        "current_user": session,
        "categories": CATEGORIES
    }


# ---------------- HOME ----------------

@app.route("/")
def home():
    return render_template("index.html")


# ---------------- REGISTRATION ----------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        if not name or not email or len(password) < 8:
            flash(
                "Enter your name, email and a password of at least 8 characters.",
                "danger"
            )
            return render_template("auth.html", mode="register")

        conn = None

        try:
            conn = get_db()
            conn.execute(
                """
                INSERT INTO users (name, email, phone, password_hash)
                VALUES (?, ?, ?, ?)
                """,
                (name, email, phone, generate_password_hash(password))
            )
            conn.commit()

            flash("Account created successfully. Please log in.", "success")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("This email is already registered.", "danger")

        except sqlite3.Error:
            app.logger.exception("Registration error")
            flash("Unable to save your account. Please try again.", "danger")

        finally:
            if conn:
                conn.close()

    return render_template("auth.html", mode="register")


# ---------------- LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = None

        try:
            conn = get_db()

            user = conn.execute(
                "SELECT * FROM users WHERE email = ?",
                (email,)
            ).fetchone()

            if user and check_password_hash(user["password_hash"], password):

                session.clear()
                session["user_id"] = user["id"]
                session["name"] = user["name"]
                session["role"] = user["role"]

                flash("Welcome to GramConnect AI!", "success")

                if user["role"] == "official":
                    return redirect(url_for("official_dashboard"))

                return redirect(url_for("citizen_dashboard"))

            flash("Incorrect email or password.", "danger")

        except sqlite3.Error:
            app.logger.exception("Login error")
            flash("Unable to access the database.", "danger")

        finally:
            if conn:
                conn.close()

    return render_template("auth.html", mode="login")


# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out.", "success")
    return redirect(url_for("home"))


# ---------------- NEW COMPLAINT ----------------

@app.route("/complaints/new", methods=["GET", "POST"])
@login_required
def new_complaint():

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        village = request.form.get("village", "").strip()
        gram_panchayat = request.form.get("gram_panchayat", "").strip()
        ward = request.form.get("ward", "").strip()
        landmark = request.form.get("landmark", "").strip()

        photos = [
            photo for photo in request.files.getlist("photos")
            if photo and photo.filename
        ]

        if not all([title, category, description, village, gram_panchayat]):
            flash("Please fill in all required fields.", "danger")
            return redirect(url_for("new_complaint"))

        if category not in CATEGORIES:
            flash("Please select a valid category.", "danger")
            return redirect(url_for("new_complaint"))

        if len(description) < 15:
            flash("Please describe the issue in at least 15 characters.", "danger")
            return redirect(url_for("new_complaint"))

        if len(photos) > 5:
            flash("You can upload a maximum of five photos.", "danger")
            return redirect(url_for("new_complaint"))

        saved_files = []
        conn = None

        try:
            for photo in photos:

                extension = (
                    photo.filename.rsplit(".", 1)[-1].lower()
                    if "." in photo.filename else ""
                )

                if extension not in ALLOWED_EXTENSIONS:
                    raise ValueError("Only JPG, PNG and WEBP photos are allowed.")

                try:
                    image = Image.open(photo.stream)
                    image.verify()
                except (UnidentifiedImageError, OSError):
                    raise ValueError("One of the selected files is not a valid image.")

                photo.stream.seek(0)

                filename = f"{uuid.uuid4().hex}.{extension}"
                photo.save(UPLOAD_FOLDER / filename)
                saved_files.append(filename)

            analysis = analyze_complaint(category, title, description)

            tracking_code = "GC-" + uuid.uuid4().hex[:10].upper()

            conn = get_db()

            cursor = conn.execute(
                """
                INSERT INTO complaints (
                    tracking_code, user_id, title, category,
                    description, village, gram_panchayat, ward,
                    landmark, priority, assigned_department, ai_summary
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tracking_code, session["user_id"], title, category,
                    description, village, gram_panchayat, ward,
                    landmark, analysis["priority"],
                    analysis["department"], analysis["summary"]
                )
            )

            complaint_id = cursor.lastrowid

            for filename in saved_files:
                conn.execute(
                    """
                    INSERT INTO complaint_photos (complaint_id, filename)
                    VALUES (?, ?)
                    """,
                    (complaint_id, filename)
                )

            conn.execute(
                """
                INSERT INTO complaint_updates
                (complaint_id, status, message, updated_by)
                VALUES (?, ?, ?, ?)
                """,
                (
                    complaint_id, "Submitted",
                    "Your complaint has been received.",
                    session["user_id"]
                )
            )

            conn.commit()

            flash(
                f"Complaint submitted! Tracking ID: {tracking_code}",
                "success"
            )

            return redirect(
                url_for("complaint_detail", complaint_id=complaint_id)
            )

        except ValueError as error:
            for filename in saved_files:
                (UPLOAD_FOLDER / filename).unlink(missing_ok=True)
            flash(str(error), "danger")

        except sqlite3.Error:
            if conn:
                conn.rollback()
            for filename in saved_files:
                (UPLOAD_FOLDER / filename).unlink(missing_ok=True)
            app.logger.exception("Complaint submission error")
            flash("Unable to save complaint. Please try again.", "danger")

        finally:
            if conn:
                conn.close()

    return render_template("new_complaint.html")


# ---------------- CITIZEN DASHBOARD ----------------

@app.route("/dashboard")
@login_required
def citizen_dashboard():

    if session.get("role") == "official":
        return redirect(url_for("official_dashboard"))

    conn = get_db()

    complaints = conn.execute(
        """
        SELECT * FROM complaints
        WHERE user_id = ?
        ORDER BY created_at DESC
        """,
        (session["user_id"],)
    ).fetchall()

    conn.close()

    return render_template(
        "citizen_dashboard.html",
        complaints=complaints
    )


# ---------------- COMPLAINT DETAILS ----------------

@app.route("/complaints/<int:complaint_id>")
@login_required
def complaint_detail(complaint_id):
    conn = get_db()

    complaint = conn.execute(
        "SELECT * FROM complaints WHERE id = ?",
        (complaint_id,)
    ).fetchone()

    if not complaint:
        conn.close()
        abort(404)

    if (
        complaint["user_id"] != session["user_id"]
        and session.get("role") != "official"
    ):
        conn.close()
        abort(403)

    photos = conn.execute(
        "SELECT * FROM complaint_photos WHERE complaint_id = ?",
        (complaint_id,)
    ).fetchall()

    updates = conn.execute(
        """
        SELECT * FROM complaint_updates
        WHERE complaint_id = ?
        ORDER BY created_at DESC
        """,
        (complaint_id,)
    ).fetchall()

    replies = conn.execute(
        """
        SELECT * FROM official_replies
        WHERE complaint_id = ?
        ORDER BY created_at DESC
        """,
        (complaint_id,)
    ).fetchall()

    conn.close()

    return render_template(
        "complaint_detail.html",
        complaint=complaint,
        photos=photos,
        updates=updates,
        replies=replies
    )
# ---------------- OFFICIAL DASHBOARD ----------------

@app.route("/official")
@official_required
def official_dashboard():

    conn = get_db()

    complaints = conn.execute(
        """
        SELECT * FROM complaints
        ORDER BY
        CASE priority
            WHEN 'Urgent' THEN 1
            WHEN 'High' THEN 2
            WHEN 'Medium' THEN 3
            ELSE 4
        END,
        created_at DESC
        """
    ).fetchall()

    conn.close()

    return render_template(
        "official_dashboard.html",
        complaints=complaints
    )


# ---------------- UPDATE COMPLAINT ----------------

@app.route(
    "/official/complaints/<int:complaint_id>/update",
    methods=["POST"]
)
@official_required
def update_complaint(complaint_id):

    status = request.form.get("status", "")
    note = request.form.get("note", "").strip()

    allowed_statuses = [
        "Under Review", "In Progress", "Resolved", "Rejected"
    ]

    if status not in allowed_statuses:
        abort(400)

    conn = get_db()

    try:
        cursor = conn.execute(
            """
            UPDATE complaints SET status = ?
            WHERE id = ?
            """,
            (status, complaint_id)
        )

        if cursor.rowcount == 0:
            abort(404)

        message = note or f"Complaint status changed to {status}."

        conn.execute(
            """
            INSERT INTO complaint_updates
            (complaint_id, status, message, updated_by)
            VALUES (?, ?, ?, ?)
            """,
            (complaint_id, status, message, session["user_id"])
        )

        conn.commit()

        flash("Complaint status updated.", "success")

    except sqlite3.Error:
        conn.rollback()
        app.logger.exception("Status update error")
        flash("Unable to update complaint.", "danger")

    finally:
        conn.close()

    return redirect(url_for("official_dashboard"))


# ---------------- SERVE PHOTOS ----------------

@app.route("/uploads/<path:filename>")
@login_required
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)


# ---------------- ERROR HANDLING ----------------

@app.errorhandler(403)
def forbidden(error):
    return "You do not have permission to access this page.", 403


@app.errorhandler(404)
def not_found(error):
    return "The requested page was not found.", 404


@app.errorhandler(413)
def file_too_large(error):
    flash("The uploaded files are too large.", "danger")
    return redirect(url_for("new_complaint"))


# ---------------- OFFICIAL REPLY WITH IMAGE ----------------

@app.route(
    "/official/complaints/<int:complaint_id>/reply",
    methods=["POST"]
)
@official_required
def reply_to_complaint(complaint_id):

    message = request.form.get("message", "").strip()
    reply_image = request.files.get("reply_image")

    if not message:
        flash("Please enter a reply message.", "danger")
        return redirect(url_for(
            "complaint_detail",
            complaint_id=complaint_id
        ))

    saved_filename = None
    conn = get_db()

    try:
        # Check whether the complaint exists
        complaint = conn.execute(
            "SELECT id FROM complaints WHERE id = ?",
            (complaint_id,)
        ).fetchone()

        if not complaint:
            abort(404)

        # Save image if the official selected one
        if reply_image and reply_image.filename:

            extension = (
                reply_image.filename.rsplit(".", 1)[-1].lower()
                if "." in reply_image.filename else ""
            )

            if extension not in ALLOWED_EXTENSIONS:
                flash("Only JPG, PNG and WEBP images are allowed.", "danger")
                return redirect(url_for(
                    "complaint_detail",
                    complaint_id=complaint_id
                ))

            try:
                image = Image.open(reply_image.stream)
                image.verify()
            except (UnidentifiedImageError, OSError):
                flash("Please upload a valid image.", "danger")
                return redirect(url_for(
                    "complaint_detail",
                    complaint_id=complaint_id
                ))

            reply_image.stream.seek(0)

            saved_filename = f"{uuid.uuid4().hex}.{extension}"
            reply_image.save(UPLOAD_FOLDER / saved_filename)

        # Save reply in database
        conn.execute(
            """
            INSERT INTO official_replies
            (complaint_id, official_id, message, image_filename)
            VALUES (?, ?, ?, ?)
            """,
            (
                complaint_id,
                session["user_id"],
                message,
                saved_filename
            )
        )

        conn.commit()

        flash("Your reply was sent to the citizen successfully!", "success")

    except sqlite3.Error:
        conn.rollback()

        if saved_filename:
            (UPLOAD_FOLDER / saved_filename).unlink(missing_ok=True)

        app.logger.exception("Official reply error")
        flash("Unable to send reply. Please try again.", "danger")

    finally:
        conn.close()

    return redirect(url_for(
        "complaint_detail",
        complaint_id=complaint_id
    ))

# ---------------- START APPLICATION ----------------

if __name__ == "__main__":
    app.run(debug=True)
