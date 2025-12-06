from flask import Flask, render_template, request, redirect, url_for, session, g, flash
import sqlite3
from datetime import date, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "change-this-secret"  # change to something random
DATABASE = "library.db"


# ---------------------------
# Database helper
# ---------------------------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(error):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with open("schema.sql", "r", encoding="utf-8") as f:
        db.executescript(f.read())
    # create default admin user
    password_hash = generate_password_hash("admin")
    db.execute(
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        ("admin", password_hash, "admin"),
    )
    db.commit()


# ---------------------------
# Utility
# ---------------------------
def login_required(role=None):
    def decorator(view):
        def wrapped_view(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                flash("You do not have permission to access this page.", "error")
                if session.get("role") == "admin":
                    return redirect(url_for("admin_home"))
                else:
                    return redirect(url_for("user_home"))
            return view(*args, **kwargs)
        wrapped_view.__name__ = view.__name__
        return wrapped_view
    return decorator


# ---------------------------
# Routes
# ---------------------------

@app.route("/init-db")
def init_db_route():
    # WARNING: Do not expose this in production.
    init_db()
    return "Database initialized with default admin (username: admin, password: admin)."


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            if user["role"] == "admin":
                return redirect(url_for("admin_home"))
            else:
                return redirect(url_for("user_home"))
        else:
            flash("Invalid username or password.", "error")

    return render_template("login.html")


@app.route("/admin/home")
@login_required(role="admin")
def admin_home():
    return render_template("admin_home.html")


@app.route("/user/home")
@login_required(role="user")
def user_home():
    return render_template("user_home.html")


# --------- Book Search (Book Available) ----------
@app.route("/books/search", methods=["GET", "POST"])
@login_required()
def book_search():
    db = get_db()
    books = []
    if request.method == "POST":
        title = request.form.get("title") or ""
        author = request.form.get("author") or ""
        category = request.form.get("category") or ""
        query = "SELECT * FROM books WHERE 1=1"
        params = []
        if title:
            query += " AND title LIKE ?"
            params.append(f"%{title}%")
        if author:
            query += " AND author LIKE ?"
            params.append(f"%{author}%")
        if category:
            query += " AND category LIKE ?"
            params.append(f"%{category}%")

        books = db.execute(query, tuple(params)).fetchall()

        if not books:
            flash("No books found. Please modify your search.", "info")

    return render_template("book_search.html", books=books)


# --------- Add Book ----------
@app.route("/books/add", methods=["GET", "POST"])
@login_required(role="admin")
def add_book():
    if request.method == "POST":
        code = request.form.get("code")
        title = request.form.get("title")
        author = request.form.get("author")
        category = request.form.get("category")
        item_type = request.form.get("item_type")
        cost = request.form.get("cost") or 0
        procurement_date = request.form.get("procurement_date")

        if not all([code, title, author, category, item_type, procurement_date]):
            flash("All fields are mandatory.", "error")
        else:
            db = get_db()
            try:
                db.execute(
                    """
                    INSERT INTO books
                    (code, title, author, category, item_type, status, cost, procurement_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (code, title, author, category, item_type, "Available", cost, procurement_date),
                )
                db.commit()
                flash("Book added successfully.", "success")
                return redirect(url_for("add_book"))
            except sqlite3.IntegrityError:
                flash("Book code already exists.", "error")

    return render_template("add_book.html")


# --------- Update Book ----------
@app.route("/books/update", methods=["GET", "POST"])
@login_required(role="admin")
def update_book():
    db = get_db()
    book = None

    if request.method == "POST":
        code = request.form.get("code")
        title = request.form.get("title")
        author = request.form.get("author")
        category = request.form.get("category")
        item_type = request.form.get("item_type")
        status = request.form.get("status")

        if "search" in request.form:
            book = db.execute("SELECT * FROM books WHERE code = ?", (code,)).fetchone()
            if not book:
                flash("Book not found.", "error")

        elif "update" in request.form:
            if not all([code, title, author, category, item_type, status]):
                flash("All fields are mandatory.", "error")
            else:
                db.execute(
                    """
                    UPDATE books
                    SET title=?, author=?, category=?, item_type=?, status=?
                    WHERE code=?
                    """,
                    (title, author, category, item_type, status, code),
                )
                db.commit()
                flash("Book updated successfully!", "success")

    return render_template("update_book.html", book=book)


# --------- Add Membership ----------
@app.route("/memberships/add", methods=["GET", "POST"])
@login_required(role="admin")
def add_membership():
    if request.method == "POST":
        membership_no = request.form.get("membership_no")
        name = request.form.get("name")
        mtype = request.form.get("type")
        start_date = request.form.get("start_date")
        duration_months = int(request.form.get("duration_months") or 6)

        if not all([membership_no, name, mtype, start_date]):
            flash("All fields are mandatory.", "error")
        else:
            start = date.fromisoformat(start_date)
            end = start + timedelta(days=30 * duration_months)
            db = get_db()
            try:
                db.execute(
                    """
                    INSERT INTO memberships
                    (membership_no, name, type, start_date, end_date, status)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (membership_no, name, mtype, start.isoformat(), end.isoformat(), "Active"),
                )
                db.commit()
                flash("Membership added successfully.", "success")
                return redirect(url_for("add_membership"))
            except sqlite3.IntegrityError:
                flash("Membership number already exists.", "error")

    return render_template("add_membership.html")


# --------- Update Membership ----------
@app.route("/memberships/update", methods=["GET", "POST"])
@login_required(role="admin")
def update_membership():
    db = get_db()
    member = None

    if request.method == "POST":
        membership_no = request.form.get("membership_no")
        name = request.form.get("name")
        mtype = request.form.get("type")
        status = request.form.get("status")

        if "search" in request.form:
            member = db.execute(
                "SELECT * FROM memberships WHERE membership_no = ?",
                (membership_no,),
            ).fetchone()
            if not member:
                flash("Membership not found.", "error")

        elif "update" in request.form:
            if not all([membership_no, name, mtype, status]):
                flash("All fields are mandatory.", "error")
            else:
                db.execute(
                    "UPDATE memberships SET name=?, type=?, status=? WHERE membership_no=?",
                    (name, mtype, status, membership_no),
                )
                db.commit()
                flash("Membership updated successfully!", "success")

    return render_template("update_membership.html", member=member)


# --------- User Management ----------
@app.route("/admin/users", methods=["GET", "POST"])
@login_required(role="admin")
def user_management():
    db = get_db()

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        role = request.form.get("role")

        if not all([username, password, role]):
            flash("All fields are required.", "error")
        else:
            try:
                password_hash = generate_password_hash(password)
                db.execute(
                    "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                    (username, password_hash, role),
                )
                db.commit()
                flash("User added successfully!", "success")
            except sqlite3.IntegrityError:
                flash("Username already exists!", "error")

    users = db.execute("SELECT id, username, role FROM users").fetchall()
    return render_template("user_management.html", users=users)


# --------- Book Issue ----------
@app.route("/books/issue", methods=["GET", "POST"])
@login_required()
def book_issue():
    db = get_db()
    if request.method == "POST":
        code = request.form.get("code")
        membership_no = request.form.get("membership_no")
        issue_date_str = request.form.get("issue_date")

        if not all([code, membership_no, issue_date_str]):
            flash("Book code, membership number and issue date are mandatory.", "error")
        else:
            issue_date = date.fromisoformat(issue_date_str)
            today = date.today()
            if issue_date < today:
                flash("Issue Date cannot be earlier than today.", "error")
            else:
                book = db.execute(
                    "SELECT * FROM books WHERE code = ?", (code,)
                ).fetchone()
                member = db.execute(
                    "SELECT * FROM memberships WHERE membership_no = ?", (membership_no,)
                ).fetchone()

                if not book:
                    flash("Book not found.", "error")
                elif book["status"] != "Available":
                    flash("Book is not available for issue.", "error")
                elif not member:
                    flash("Membership not found.", "error")
                elif member["status"] != "Active":
                    flash("Membership is not active.", "error")
                else:
                    due_date = issue_date + timedelta(days=7)
                    db.execute(
                        """
                        INSERT INTO issues (book_id, membership_id, issue_date, due_date)
                        VALUES (?, ?, ?, ?)
                        """,
                        (book["id"], member["id"], issue_date.isoformat(), due_date.isoformat()),
                    )
                    db.execute(
                        "UPDATE books SET status = 'Issued' WHERE id = ?",
                        (book["id"],),
                    )
                    db.commit()
                    flash("Book issued successfully.", "success")

    return render_template("book_issue.html")


# --------- Return Book ----------
@app.route("/books/return", methods=["GET", "POST"])
@login_required()
def book_return():
    db = get_db()
    issue_record = None
    fine = 0

    if request.method == "POST":
        code = request.form.get("code")
        membership_no = request.form.get("membership_no")
        return_date_str = request.form.get("return_date")

        if not all([code, membership_no, return_date_str]):
            flash("All fields are mandatory.", "error")
        else:
            return_date = date.fromisoformat(return_date_str)

            book = db.execute(
                "SELECT * FROM books WHERE code = ?", (code,)
            ).fetchone()
            member = db.execute(
                "SELECT * FROM memberships WHERE membership_no = ?", (membership_no,)
            ).fetchone()

            if not book or not member:
                flash("Book or membership not found.", "error")
            else:
                issue_record = db.execute(
                    """
                    SELECT * FROM issues
                    WHERE book_id = ? AND membership_id = ? AND return_date IS NULL
                    """,
                    (book["id"], member["id"]),
                ).fetchone()

                if not issue_record:
                    flash("No active issue record found for this book and member.", "error")
                else:
                    due = date.fromisoformat(issue_record["due_date"])
                    if return_date > due:
                        days_late = (return_date - due).days
                        fine = days_late * 10  # Rs 10 per day late
                    else:
                        fine = 0

                    db.execute(
                        """
                        UPDATE issues
                        SET return_date = ?, fine = ?
                        WHERE id = ?
                        """,
                        (return_date.isoformat(), fine, issue_record["id"]),
                    )
                    db.execute(
                        "UPDATE books SET status = 'Available' WHERE id = ?",
                        (book["id"],),
                    )
                    db.commit()
                    flash(f"Book returned. Fine = Rs {fine}", "success")

    return render_template("book_return.html")


# --------- Reports ----------
@app.route("/reports/master-books")
@login_required(role="admin")
def master_books():
    db = get_db()
    books = db.execute("SELECT * FROM books").fetchall()
    return render_template("master_books.html", books=books)


@app.route("/reports/active-issues")
@login_required(role="admin")
def active_issues():
    db = get_db()
    rows = db.execute(
        """
        SELECT issues.*, books.code, books.title, memberships.membership_no, memberships.name
        FROM issues
        JOIN books ON books.id = issues.book_id
        JOIN memberships ON memberships.id = issues.membership_id
        WHERE issues.return_date IS NULL
        """
    ).fetchall()
    return render_template("active_issues.html", issues=rows)


@app.route("/reports/overdue")
@login_required(role="admin")
def overdue_returns():
    today = date.today().isoformat()
    db = get_db()
    rows = db.execute(
        """
        SELECT issues.*, books.code, books.title, memberships.membership_no, memberships.name
        FROM issues
        JOIN books ON books.id = issues.book_id
        JOIN memberships ON memberships.id = issues.membership_id
        WHERE issues.return_date IS NULL
        AND due_date < ?
        """,
        (today,),
    ).fetchall()
    return render_template("overdue_returns.html", issues=rows)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------------------
# Main entry
# ---------------------------
if __name__ == "__main__":
    app.run(debug=True)
