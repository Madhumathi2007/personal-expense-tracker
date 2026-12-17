from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, Response
)
import sqlite3
import csv
import io
import math
from pathlib import Path
from datetime import date, datetime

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


# CREATE / UPGRADE DATABASE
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

        conn.execute("""
            CREATE TABLE IF NOT EXISTS income (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                amount REAL NOT NULL,
                description TEXT,
                income_date TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                month TEXT NOT NULL UNIQUE,
                amount REAL NOT NULL
            )
        """)


# VALIDATE AMOUNT
def valid_amount(value):
    try:
        amount = float(value)
        return amount if math.isfinite(amount) and amount > 0 else None
    except (ValueError, TypeError, OverflowError):
        return None


# VALIDATE DATE
def valid_date(value):
    try:
        return date.fromisoformat(value)
    except (ValueError, TypeError):
        return None


# HOME DASHBOARD
@app.route("/", methods=["GET", "POST"])
def index():

    if request.method == "POST":

        action = request.form.get("action", "expense")

        # ADD / EDIT EXPENSE
        if action == "expense":

            expense_id = request.form.get("expense_id", "").strip()
            category = request.form.get("category", "").strip()
            description = request.form.get("description", "").strip()
            amount = valid_amount(request.form.get("amount"))
            expense_date = request.form.get("expense_date", "").strip()

            parsed_date = valid_date(expense_date)

            if (
                category not in CATEGORIES
                or amount is None
                or parsed_date is None
                or len(description) > 200
            ):
                flash("Please enter valid expense details.", "error")
                return redirect(url_for("index"))

            try:
                with get_db() as conn:

                    if expense_id:
                        conn.execute("""
                            UPDATE expenses
                            SET category=?, amount=?,
                                description=?, expense_date=?
                            WHERE id=?
                        """, (
                            category, amount, description,
                            expense_date, int(expense_id)
                        ))

                        flash("Expense updated successfully!", "success")

                    else:
                        conn.execute("""
                            INSERT INTO expenses
                            (category, amount, description, expense_date)
                            VALUES (?, ?, ?, ?)
                        """, (
                            category, amount,
                            description, expense_date
                        ))

                        flash("Expense added successfully!", "success")

            except (ValueError, sqlite3.Error):
                flash("Unable to save expense.", "error")

        # ADD INCOME
        elif action == "income":

            source = request.form.get("source", "").strip()
            description = request.form.get("income_description", "").strip()
            amount = valid_amount(request.form.get("income_amount"))
            income_date = request.form.get("income_date", "").strip()

            if (
                not source
                or len(source) > 80
                or len(description) > 200
                or amount is None
                or valid_date(income_date) is None
            ):
                flash("Please enter valid income details.", "error")
                return redirect(url_for("index"))

            with get_db() as conn:
                conn.execute("""
                    INSERT INTO income
                    (source, amount, description, income_date)
                    VALUES (?, ?, ?, ?)
                """, (source, amount, description, income_date))

            flash("Income added successfully!", "success")

        # SET MONTHLY BUDGET
        elif action == "budget":

            budget_month = request.form.get("budget_month", "").strip()
            budget_amount = valid_amount(
                request.form.get("budget_amount")
            )

            try:
                datetime.strptime(budget_month, "%Y-%m")
                valid_month = True
            except ValueError:
                valid_month = False

            if not valid_month or budget_amount is None:
                flash("Enter a valid month and budget.", "error")
                return redirect(url_for("index"))

            with get_db() as conn:
                conn.execute("""
                    INSERT INTO budgets (month, amount)
                    VALUES (?, ?)
                    ON CONFLICT(month)
                    DO UPDATE SET amount=excluded.amount
                """, (budget_month, budget_amount))

            flash("Monthly budget saved successfully!", "success")

        return redirect(url_for("index"))

    # SELECT MONTH
    current_month = date.today().strftime("%Y-%m")
    selected_month = request.args.get("month", current_month)

    try:
        datetime.strptime(selected_month, "%Y-%m")
    except ValueError:
        selected_month = current_month

    # SEARCH AND FILTER
    search = request.args.get("search", "").strip()
    selected_category = request.args.get("category", "").strip()

    query = """
        SELECT * FROM expenses
        WHERE substr(expense_date, 1, 7) = ?
    """
    params = [selected_month]

    if search:
        query += " AND (description LIKE ? OR category LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    if selected_category in CATEGORIES:
        query += " AND category = ?"
        params.append(selected_category)

    query += " ORDER BY expense_date DESC, id DESC"

    with get_db() as conn:

        # EXPENSES
        expenses = conn.execute(query, params).fetchall()

        # SELECTED MONTH EXPENSE TOTAL
        month_expense = conn.execute("""
            SELECT COALESCE(SUM(amount), 0)
            FROM expenses
            WHERE substr(expense_date, 1, 7) = ?
        """, (selected_month,)).fetchone()[0]

        # ALL-TIME EXPENSE TOTAL
        total_expense = conn.execute("""
            SELECT COALESCE(SUM(amount), 0)
            FROM expenses
        """).fetchone()[0]

        # MONTHLY INCOME
        month_income = conn.execute("""
            SELECT COALESCE(SUM(amount), 0)
            FROM income
            WHERE substr(income_date, 1, 7) = ?
        """, (selected_month,)).fetchone()[0]

        # ALL-TIME INCOME
        total_income = conn.execute("""
            SELECT COALESCE(SUM(amount), 0)
            FROM income
        """).fetchone()[0]

        # MONTHLY BALANCE
        balance = month_income - month_expense

        # CATEGORY ANALYSIS
        category_data = conn.execute("""
            SELECT category, SUM(amount) AS total
            FROM expenses
            WHERE substr(expense_date, 1, 7) = ?
            GROUP BY category
            ORDER BY total DESC
        """, (selected_month,)).fetchall()

        # MONTHLY BUDGET
        budget = conn.execute("""
            SELECT amount FROM budgets
            WHERE month = ?
        """, (selected_month,)).fetchone()

        budget_amount = budget["amount"] if budget else 0

        remaining_budget = budget_amount - month_expense

        budget_percentage = (
            min((month_expense / budget_amount) * 100, 100)
            if budget_amount > 0 else 0
        )

        # INCOME HISTORY
        incomes = conn.execute("""
            SELECT * FROM income
            WHERE substr(income_date, 1, 7) = ?
            ORDER BY income_date DESC, id DESC
        """, (selected_month,)).fetchall()

        # MONTHLY CHART DATA
        monthly_data = conn.execute("""
            SELECT
                substr(expense_date, 1, 7) AS month,
                SUM(amount) AS total
            FROM expenses
            GROUP BY month
            ORDER BY month DESC
            LIMIT 6
        """).fetchall()

        # EDIT EXPENSE
        editing = None
        edit_id = request.args.get("edit", type=int)

        if edit_id:
            editing = conn.execute("""
                SELECT * FROM expenses WHERE id = ?
            """, (edit_id,)).fetchone()

    # REVERSE MONTHS FOR CHART
    monthly_data = list(reversed(monthly_data))

    return render_template(
        "index.html",
        expenses=expenses,
        incomes=incomes,
        total_expense=total_expense,
        total_income=total_income,
        month_expense=month_expense,
        month_income=month_income,
        balance=balance,
        budget_amount=budget_amount,
        remaining_budget=remaining_budget,
        budget_percentage=budget_percentage,
        category_data=category_data,
        monthly_data=monthly_data,
        categories=CATEGORIES,
        selected_category=selected_category,
        search=search,
        editing=editing,
        selected_month=selected_month,
        current_month=current_month,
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

    flash("Expense deleted successfully!", "success")
    return redirect(url_for("index"))


# DELETE INCOME
@app.route("/delete-income/<int:income_id>", methods=["POST"])
def delete_income(income_id):

    with get_db() as conn:
        conn.execute(
            "DELETE FROM income WHERE id = ?",
            (income_id,)
        )

    flash("Income record deleted successfully!", "success")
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


# EXPORT INCOME TO CSV
@app.route("/export-income")
def export_income():

    with get_db() as conn:
        incomes = conn.execute("""
            SELECT source, amount, description, income_date
            FROM income
            ORDER BY income_date DESC
        """).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Source", "Amount", "Description", "Date"
    ])

    for item in incomes:
        writer.writerow([
            item["source"],
            item["amount"],
            item["description"],
            item["income_date"]
        ])

    return Response(
        "\ufeff" + output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=income_report.csv"
        }
    )


# START APPLICATION
if __name__ == "__main__":
    init_db()
    app.run(debug=True)