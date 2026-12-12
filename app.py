
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import date, datetime
import calendar

app = Flask(__name__)
app.secret_key = "planova-development-secret-key"

# Temporary storage - no database
users = {}
user_data = {}


def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        email = session.get("user")

        if not email or email not in users:
            session.clear()
            flash("Please login first.", "warning")
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


def get_data():
    email = session["user"]

    if email not in user_data:
        user_data[email] = {
            "tasks": [],
            "notes": [],
            "assignments": [],
            "events": []
        }

    # Supports users created before this update
    user_data[email].setdefault("tasks", [])
    user_data[email].setdefault("notes", [])
    user_data[email].setdefault("assignments", [])
    user_data[email].setdefault("events", [])

    return user_data[email]


def next_id(items):
    return max((item["id"] for item in items), default=0) + 1


@app.route("/")
def home():
    if "user" in session:
        return redirect(url_for("dashboard"))

    return render_template("index.html")


# Registration
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.", "danger")

        elif email in users:
            flash("Account already exists. Please login.", "warning")

        elif len(password) < 6:
            flash("Password must have at least 6 characters.", "danger")

        else:
            users[email] = {
                "name": name,
                "password": generate_password_hash(password)
            }

            user_data[email] = {
                "tasks": [],
                "notes": [],
                "assignments": [],
                "events": []
            }

            flash("Registration successful! Please login.", "success")
            return redirect(url_for("login"))

    return render_template("register.html")


# Login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = users.get(email)

        if user and check_password_hash(user["password"], password):
            session["user"] = email
            flash("Welcome to Planova!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


# Dashboard
@app.route("/dashboard")
@login_required
def dashboard():
    data = get_data()
    user = users[session["user"]]

    return render_template(
        "dashboard.html",
        name=user["name"],
        tasks=data["tasks"],
        notes=data["notes"],
        assignments=data["assignments"],
        today=date.today().strftime("%d %B %Y")
    )


# Tasks
@app.route("/tasks", methods=["GET", "POST"])
@login_required
def tasks():
    data = get_data()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        due_date = request.form.get("due_date", "")

        if title:
            data["tasks"].append({
                "id": next_id(data["tasks"]),
                "title": title,
                "due_date": due_date,
                "done": False
            })
            flash("Task added successfully!", "success")
        else:
            flash("Please enter a task name.", "danger")

        return redirect(url_for("tasks"))

    return render_template("tasks.html", tasks=data["tasks"])


@app.route("/task/toggle/<int:task_id>", methods=["POST"])
@login_required
def toggle_task(task_id):
    data = get_data()

    for task in data["tasks"]:
        if task["id"] == task_id:
            task["done"] = not task["done"]
            break

    return redirect(url_for("tasks"))


@app.route("/task/delete/<int:task_id>", methods=["POST"])
@login_required
def delete_task(task_id):
    data = get_data()

    data["tasks"] = [
        task for task in data["tasks"]
        if task["id"] != task_id
    ]

    flash("Task deleted.", "success")
    return redirect(url_for("tasks"))


# Notes
@app.route("/notes", methods=["GET", "POST"])
@login_required
def notes():
    data = get_data()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()

        if title and content:
            data["notes"].append({
                "id": next_id(data["notes"]),
                "title": title,
                "content": content
            })
            flash("Note saved successfully!", "success")
        else:
            flash("Please enter both a title and note content.", "danger")

        return redirect(url_for("notes"))

    return render_template("notes.html", notes=data["notes"])


@app.route("/note/delete/<int:note_id>", methods=["POST"])
@login_required
def delete_note(note_id):
    data = get_data()

    data["notes"] = [
        note for note in data["notes"]
        if note["id"] != note_id
    ]

    flash("Note deleted.", "success")
    return redirect(url_for("notes"))


# Assignments
@app.route("/assignments", methods=["GET", "POST"])
@login_required
def assignments():
    data = get_data()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        subject = request.form.get("subject", "").strip()
        deadline = request.form.get("deadline", "")

        if title and subject:
            data["assignments"].append({
                "id": next_id(data["assignments"]),
                "title": title,
                "subject": subject,
                "deadline": deadline,
                "done": False
            })
            flash("Assignment added!", "success")
        else:
            flash("Please enter an assignment title and subject.", "danger")

        return redirect(url_for("assignments"))

    return render_template(
        "assignments.html",
        assignments=data["assignments"]
    )


@app.route("/assignment/toggle/<int:assignment_id>", methods=["POST"])
@login_required
def toggle_assignment(assignment_id):
    data = get_data()

    for assignment in data["assignments"]:
        if assignment["id"] == assignment_id:
            assignment["done"] = not assignment["done"]
            break

    return redirect(url_for("assignments"))


@app.route("/assignment/delete/<int:assignment_id>", methods=["POST"])
@login_required
def delete_assignment(assignment_id):
    data = get_data()

    data["assignments"] = [
        item for item in data["assignments"]
        if item["id"] != assignment_id
    ]

    flash("Assignment deleted.", "success")
    return redirect(url_for("assignments"))


# Calendar
@app.route("/calendar")
@login_required
def calendar_page():
    data = get_data()

    today = date.today()
    month = request.args.get("month", today.month, type=int)
    year = request.args.get("year", today.year, type=int)

    if month < 1 or month > 12 or year < 1900 or year > 2100:
        month = today.month
        year = today.year

    month_calendar = calendar.Calendar(
        firstweekday=0
    ).monthdayscalendar(year, month)

    # Collect personal events
    events = list(data["events"])

    # Automatically include assignment deadlines
    for assignment in data["assignments"]:
        if assignment["deadline"]:
            events.append({
                "id": "assignment-" + str(assignment["id"]),
                "title": assignment["title"],
                "date": assignment["deadline"],
                "type": "Assignment",
                "subject": assignment["subject"],
                "done": assignment["done"]
            })

    # Events for the selected month
    monthly_events = {}

    for event in events:
        try:
            event_date = datetime.strptime(
                event["date"], "%Y-%m-%d"
            ).date()

            if event_date.month == month and event_date.year == year:
                monthly_events.setdefault(event_date.day, []).append(event)

        except (ValueError, TypeError, KeyError):
            continue

    previous_month = month - 1
    previous_year = year

    if previous_month == 0:
        previous_month = 12
        previous_year -= 1

    next_month = month + 1
    next_year = year

    if next_month == 13:
        next_month = 1
        next_year += 1

    return render_template(
        "calendar.html",
        month=month,
        year=year,
        month_name=calendar.month_name[month],
        month_calendar=month_calendar,
        monthly_events=monthly_events,
        today=today,
        previous_month=previous_month,
        previous_year=previous_year,
        next_month=next_month,
        next_year=next_year
    )


# Add personal calendar event
@app.route("/calendar/add", methods=["POST"])
@login_required
def add_calendar_event():
    data = get_data()

    title = request.form.get("title", "").strip()
    event_date = request.form.get("event_date", "")
    description = request.form.get("description", "").strip()

    try:
        datetime.strptime(event_date, "%Y-%m-%d")
        valid_date = True
    except ValueError:
        valid_date = False

    if title and valid_date:
        data["events"].append({
            "id": next_id(data["events"]),
            "title": title,
            "date": event_date,
            "description": description,
            "type": "Personal"
        })

        flash("Calendar event added successfully!", "success")
    else:
        flash("Please enter a valid event title and date.", "danger")

    return redirect(url_for("calendar_page"))


# Delete personal calendar event
@app.route("/calendar/delete/<int:event_id>", methods=["POST"])
@login_required
def delete_calendar_event(event_id):
    data = get_data()

    data["events"] = [
        event for event in data["events"]
        if event["id"] != event_id
    ]

    flash("Calendar event deleted.", "success")
    return redirect(url_for("calendar_page"))


# My Profile
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    email = session["user"]
    user = users[email]

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        new_email = request.form.get("email", "").strip().lower()

        if not name or not new_email:
            flash("Please fill in your name and email.", "danger")

        elif new_email != email and new_email in users:
            flash("This email is already registered.", "warning")

        else:
            # Move user data to the new email if changed
            if new_email != email:
                users[new_email] = users.pop(email)
                user_data[new_email] = user_data.pop(email)
                session["user"] = new_email

            users[new_email]["name"] = name

            flash("Profile updated successfully!", "success")
            return redirect(url_for("profile"))

    return render_template(
        "profile.html",
        user=user,
        email=session["user"]
    )


# Change password
@app.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    user = users[session["user"]]

    if request.method == "POST":
        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not check_password_hash(user["password"], current_password):
            flash("Current password is incorrect.", "danger")

        elif len(new_password) < 6:
            flash("New password must have at least 6 characters.", "danger")

        elif new_password != confirm_password:
            flash("New passwords do not match.", "danger")

        else:
            user["password"] = generate_password_hash(new_password)
            flash("Password changed successfully!", "success")
            return redirect(url_for("profile"))

    return render_template("change_password.html")


# Logout
@app.route("/logout", methods=["GET"])
def logout():
    session.clear()
    flash("You have logged out successfully.", "success")
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)
