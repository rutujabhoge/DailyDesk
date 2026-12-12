import os
from datetime import datetime, date
from urllib.parse import urlparse

from flask import Flask, render_template, redirect, url_for, flash, request
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deploying")
database_url = os.environ.get("DATABASE_URL", "sqlite:///dailydesk.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message_category = "info"


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    tasks = db.relationship("Task", backref="user", cascade="all, delete-orphan")
    reminders = db.relationship("Reminder", backref="user", cascade="all, delete-orphan")
    expenses = db.relationship("Expense", backref="user", cascade="all, delete-orphan")
    groceries = db.relationship("Grocery", backref="user", cascade="all, delete-orphan")
    notes = db.relationship("Note", backref="user", cascade="all, delete-orphan")


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    due_date = db.Column(db.Date, nullable=True)
    priority = db.Column(db.String(20), default="Medium")
    completed = db.Column(db.Boolean, default=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)


class Reminder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    remind_at = db.Column(db.DateTime, nullable=False)
    details = db.Column(db.String(500), default="")
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)


class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(60), default="Other")
    spent_on = db.Column(db.Date, nullable=False, default=date.today)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)


class Grocery(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item = db.Column(db.String(160), nullable=False)
    quantity = db.Column(db.String(80), default="1")
    bought = db.Column(db.Boolean, default=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)


class Note(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    content = db.Column(db.Text, default="")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@app.template_filter("money")
def money(value):
    return "₹{:,.2f}".format(value or 0)


@app.context_processor
def inject_today():
    return {"today": date.today()}


@app.route("/")
def home():
    return redirect(url_for("dashboard") if current_user.is_authenticated else url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter your name and email. Password must be at least 8 characters.", "error")
        elif User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "error")
        else:
            user = User(name=name, email=email, password_hash=generate_password_hash(password))
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Welcome to DailyDesk!", "success")
            return redirect(url_for("dashboard"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "error")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "success")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    tasks = Task.query.filter_by(user_id=current_user.id).order_by(Task.completed, Task.due_date.asc()).limit(6).all()
    reminders = Reminder.query.filter_by(user_id=current_user.id).order_by(Reminder.remind_at.asc()).limit(4).all()
    month_start = date.today().replace(day=1)
    expenses = Expense.query.filter(Expense.user_id == current_user.id, Expense.spent_on >= month_start).all()
    total = sum(x.amount for x in expenses)
    category_totals = {}
    for expense in expenses:
        category_totals[expense.category] = category_totals.get(expense.category, 0) + expense.amount
    return render_template("dashboard.html", tasks=tasks, reminders=reminders,
                           total=total, task_count=Task.query.filter_by(user_id=current_user.id, completed=False).count(),
                           grocery_count=Grocery.query.filter_by(user_id=current_user.id, bought=False).count(),
                           note_count=Note.query.filter_by(user_id=current_user.id).count(),
                           chart_labels=list(category_totals.keys()), chart_values=list(category_totals.values()))


@app.route("/tasks", methods=["GET", "POST"])
@login_required
def tasks():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if title:
            due = request.form.get("due_date")
            db.session.add(Task(title=title, due_date=date.fromisoformat(due) if due else None,
                                priority=request.form.get("priority", "Medium"), user_id=current_user.id))
            db.session.commit()
            flash("Task added.", "success")
        return redirect(url_for("tasks"))
    items = Task.query.filter_by(user_id=current_user.id).order_by(Task.completed, Task.due_date.asc()).all()
    return render_template("tasks.html", items=items)


@app.post("/tasks/<int:item_id>/toggle")
@login_required
def toggle_task(item_id):
    item = db.get_or_404(Task, item_id)
    if item.user_id != current_user.id:
        return redirect(url_for("tasks"))
    item.completed = not item.completed
    db.session.commit()
    return redirect(url_for("tasks"))


@app.post("/tasks/<int:item_id>/delete")
@login_required
def delete_task(item_id):
    item = db.get_or_404(Task, item_id)
    if item.user_id == current_user.id:
        db.session.delete(item)
        db.session.commit()
    return redirect(url_for("tasks"))


@app.route("/reminders", methods=["GET", "POST"])
@login_required
def reminders():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        when = request.form.get("remind_at", "")
        if title and when:
            db.session.add(Reminder(title=title, remind_at=datetime.fromisoformat(when),
                                    details=request.form.get("details", "").strip(), user_id=current_user.id))
            db.session.commit()
            flash("Reminder saved.", "success")
        return redirect(url_for("reminders"))
    items = Reminder.query.filter_by(user_id=current_user.id).order_by(Reminder.remind_at.asc()).all()
    return render_template("reminders.html", items=items)


@app.post("/reminders/<int:item_id>/delete")
@login_required
def delete_reminder(item_id):
    item = db.get_or_404(Reminder, item_id)
    if item.user_id == current_user.id:
        db.session.delete(item)
        db.session.commit()
    return redirect(url_for("reminders"))


@app.route("/expenses", methods=["GET", "POST"])
@login_required
def expenses():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        amount = request.form.get("amount", "0")
        spent = request.form.get("spent_on") or date.today().isoformat()
        try:
            value = float(amount)
            if title and value > 0:
                db.session.add(Expense(title=title, amount=value, category=request.form.get("category", "Other"),
                                       spent_on=date.fromisoformat(spent), user_id=current_user.id))
                db.session.commit()
                flash("Expense added.", "success")
            else:
                flash("Enter a description and an amount greater than zero.", "error")
        except ValueError:
            flash("Please enter a valid amount and date.", "error")
        return redirect(url_for("expenses"))
    items = Expense.query.filter_by(user_id=current_user.id).order_by(Expense.spent_on.desc()).all()
    month_start = date.today().replace(day=1)
    monthly_total = sum(x.amount for x in Expense.query.filter(Expense.user_id == current_user.id, Expense.spent_on >= month_start).all())
    return render_template("expenses.html", items=items, monthly_total=monthly_total)


@app.post("/expenses/<int:item_id>/delete")
@login_required
def delete_expense(item_id):
    item = db.get_or_404(Expense, item_id)
    if item.user_id == current_user.id:
        db.session.delete(item)
        db.session.commit()
    return redirect(url_for("expenses"))


@app.route("/groceries", methods=["GET", "POST"])
@login_required
def groceries():
    if request.method == "POST":
        item = request.form.get("item", "").strip()
        if item:
            db.session.add(Grocery(item=item, quantity=request.form.get("quantity", "1").strip(),
                                   user_id=current_user.id))
            db.session.commit()
        return redirect(url_for("groceries"))
    items = Grocery.query.filter_by(user_id=current_user.id).order_by(Grocery.bought, Grocery.id.desc()).all()
    return render_template("groceries.html", items=items)


@app.post("/groceries/<int:item_id>/toggle")
@login_required
def toggle_grocery(item_id):
    item = db.get_or_404(Grocery, item_id)
    if item.user_id == current_user.id:
        item.bought = not item.bought
        db.session.commit()
    return redirect(url_for("groceries"))


@app.post("/groceries/<int:item_id>/delete")
@login_required
def delete_grocery(item_id):
    item = db.get_or_404(Grocery, item_id)
    if item.user_id == current_user.id:
        db.session.delete(item)
        db.session.commit()
    return redirect(url_for("groceries"))


@app.route("/notes", methods=["GET", "POST"])
@login_required
def notes():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if title:
            db.session.add(Note(title=title, content=request.form.get("content", "").strip(), user_id=current_user.id))
            db.session.commit()
            flash("Note saved.", "success")
        return redirect(url_for("notes"))
    items = Note.query.filter_by(user_id=current_user.id).order_by(Note.updated_at.desc()).all()
    return render_template("notes.html", items=items)


@app.post("/notes/<int:item_id>/delete")
@login_required
def delete_note(item_id):
    item = db.get_or_404(Note, item_id)
    if item.user_id == current_user.id:
        db.session.delete(item)
        db.session.commit()
    return redirect(url_for("notes"))


@app.route("/calendar")
@login_required
def calendar():
    task_items = Task.query.filter_by(user_id=current_user.id).filter(Task.due_date.isnot(None)).all()
    reminder_items = Reminder.query.filter_by(user_id=current_user.id).all()
    events = [{"title": t.title, "date": t.due_date.isoformat(), "kind": "Task"} for t in task_items]
    events += [{"title": r.title, "date": r.remind_at.date().isoformat(), "kind": "Reminder"} for r in reminder_items]
    return render_template("calendar.html", events=events)


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
