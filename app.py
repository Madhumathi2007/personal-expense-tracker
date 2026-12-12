from flask import Flask, render_template, request, redirect, url_for, flash, Response
import sqlite3
import csv
import io
from pathlib import Path
from datetime import date

app = Flask(__name__)
app.secret_key = "expense_tracker_local_secret"

DB_FILE = Path(__file__).with_name("expenses.db")

CATEGORIES = [
    "Food",
    "Transport",
    "Shopping",
    "Education",
    "Entertainment",
    "Health",
    "Bills",
    "Other"
]


# DATABASE CONNECTION
def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


# CREATE DATABASE TABLE
def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                description TEXT,
                expense_date TEXT NOT NULL
            )
        """)


# HOME PAGE AND ADD / EDIT EXPENSE
@app.route("/", methods=["GET", "POST"])
def index():

    if request.method == "POST":
        expense_id = request.form.get("expense_id", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        amount_text = request.form.get("amount", "").strip()
        expense_date = request.form.get("expense_date", "").strip()

        try:
            amount = float(amount_text)

            if amount <= 0:
                raise ValueError

            if category not in CATEGORIES:
                raise ValueError

            date.fromisoformat(expense_date)

            if len(description) > 200:
                raise ValueError

            with get_db() as conn:

                if expense_id:
                    conn.execute("""
                        UPDATE expenses
                        SET category=?, amount=?, description=?,
                            expense_date=?
                        WHERE id=?
                    """, (
                        category, amount, description,
                        expense_date, int(expense_id)
                    ))
                    flash("Expense updated successfully!")

                else:
                    conn.execute("""
                        INSERT INTO expenses
                        (category, amount, description, expense_date)
                        VALUES (?, ?, ?, ?)
                    """, (
                        category, amount, description, expense_date
                    ))
                    flash("Expense added successfully!")

        except (ValueError, OverflowError):
            flash("Please enter valid expense details.")

        return redirect(url_for("index"))

    # SEARCH AND FILTER
    search = request.args.get("search", "").strip()
    selected_category = request.args.get("category", "").strip()

    query = "SELECT * FROM expenses WHERE 1=1"
    params = []

    if search:
        query += " AND (description LIKE ? OR category LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    if selected_category in CATEGORIES:
        query += " AND category = ?"
        params.append(selected_category)

    query += " ORDER BY expense_date DESC, id DESC"

    with get_db() as conn:
        expenses = conn.execute(query, params).fetchall()

        total = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM expenses"
        ).fetchone()[0]

        month_total = conn.execute("""
            SELECT COALESCE(SUM(amount), 0)
            FROM expenses
            WHERE substr(expense_date, 1, 7) = ?
        """, (date.today().strftime("%Y-%m"),)).fetchone()[0]

        category_data = conn.execute("""
            SELECT category, SUM(amount) AS total
            FROM expenses
            GROUP BY category
            ORDER BY total DESC
        """).fetchall()

        editing = None
        edit_id = request.args.get("edit", type=int)

        if edit_id:
            editing = conn.execute(
                "SELECT * FROM expenses WHERE id = ?",
                (edit_id,)
            ).fetchone()

    return render_template(
        "index.html",
        expenses=expenses,
        total=total,
        month_total=month_total,
        category_data=category_data,
        categories=CATEGORIES,
        selected_category=selected_category,
        search=search,
        editing=editing,
        today=date.today().isoformat()
    )


# DELETE EXPENSE
@app.route("/delete/<int:expense_id>", methods=["POST"])
def delete_expense(expense_id):

    with get_db() as conn:
        conn.execute(
            "DELETE FROM expenses WHERE id = ?",
            (expense_id,)
        )

    flash("Expense deleted successfully!")
    return redirect(url_for("index"))


# EXPORT EXPENSES TO CSV
@app.route("/export")
def export_expenses():

    with get_db() as conn:
        expenses = conn.execute("""
            SELECT category, amount, description, expense_date
            FROM expenses
            ORDER BY expense_date DESC
        """).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Category", "Amount", "Description", "Date"
    ])

    for expense in expenses:
        writer.writerow([
            expense["category"],
            expense["amount"],
            expense["description"],
            expense["expense_date"]
        ])

    return Response(
        "\ufeff" + output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=expenses_report.csv"
        }
    )

 
# START APPLICATION
if __name__ == "__main__":
    init_db()
    app.run(debug=True)