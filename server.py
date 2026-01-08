from flask import Flask, jsonify, request, render_template
import sqlite3
from datetime import date

app = Flask(__name__)

DB_NAME = "budget_manager.db"


# ------------------------
# Database Initialization
# ------------------------
def init_db():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON;")  # SQLite: enable FK enforcement
    cursor = conn.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    # Expenses table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            description TEXT NOT NULL,
            amount INTEGER NOT NULL,
            date TEXT NOT NULL,
            category TEXT NOT NULL,
            user_id INTEGER,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()


# ------------------------
# Health Check
# ------------------------
@app.get("/api/health")
def health_check():
    return jsonify({"status": "OK"}), 200


# ------------------------
# Register User
# ------------------------
@app.post("/api/register")
def register():
    data = request.get_json() or {}

    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"error": "Username and password required"}), 400

    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            (username, password),
        )

        conn.commit()
        conn.close()

        return jsonify({"message": "User registered successfully"}), 201

    except sqlite3.IntegrityError:
        return jsonify({"error": "Username already exists"}), 409


# ------------------------
# Get All Users
# ------------------------
@app.get("/api/users")
def get_users():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT id, username FROM users")
    rows = cursor.fetchall()
    conn.close()

    users = []
    for row in rows:
        users.append({
            "id": row["id"],
            "username": row["username"]
        })

    return jsonify({
        "success": True,
        "message": "Users retrieved successfully",
        "data": users
    }), 200


# ------------------------
# Get User By ID
# ------------------------
@app.get("/api/users/<int:user_id>")
def get_user_by_id(user_id):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT id, username FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()

    if row is None:
        return jsonify({
            "success": False,
            "message": "User not found",
            "data": None
        }), 404

    return jsonify({
        "success": True,
        "message": "User retrieved successfully",
        "data": {
            "id": row["id"],
            "username": row["username"]
        }
    }), 200


# ------------------------
# Delete User
# ------------------------
@app.delete("/api/users/<int:user_id>")
def delete_user(user_id):
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON;")
    cursor = conn.cursor()

    cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    deleted = cursor.rowcount
    conn.close()

    if deleted == 0:
        return jsonify({
            "success": False,
            "message": "User not found",
            "data": None
        }), 404

    return jsonify({
        "success": True,
        "message": f"User {user_id} deleted successfully",
        "data": {"deleted_id": user_id}
    }), 200


# ------------------------
# Update User
# ------------------------
@app.put("/api/users/<int:user_id>")
def update_user(user_id):
    data = request.get_json() or {}

    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({
            "success": False,
            "message": "Username and password are required",
            "data": None
        }), 400

    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE users
            SET username = ?, password = ?
            WHERE id = ?
            """,
            (username, password, user_id)
        )

        conn.commit()
        updated = cursor.rowcount
        conn.close()

        if updated == 0:
            return jsonify({
                "success": False,
                "message": "User not found",
                "data": None
            }), 404

        return jsonify({
            "success": True,
            "message": "User updated successfully",
            "data": {
                "id": user_id,
                "username": username
            }
        }), 200

    except sqlite3.IntegrityError:
        return jsonify({
            "success": False,
            "message": "Username already exists",
            "data": None
        }), 409


#--------------Expenses--------------

@app.post("/api/expenses")
def create_expense():
    data = request.get_json() or {}

    title = data.get("title")  # optional
    description = data.get("description")
    amount = data.get("amount")
    category = data.get("category")
    user_id = data.get("user_id")

    # Store today's date as ISO string: "YYYY-MM-DD"
    date_str = date.today().isoformat()

    # Basic validation (matches NOT NULL columns)
    if not description or amount is None or not category or not user_id:
        return jsonify({
            "success": False,
            "message": "description, amount, category, and user_id are required",
            "data": None
        }), 400

    try:
        conn = sqlite3.connect(DB_NAME)
        conn.execute("PRAGMA foreign_keys = ON;")
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO expenses (title, description, amount, date, category, user_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (title, description, amount, date_str, category, user_id))

        conn.commit()
        expense_id = cursor.lastrowid
        conn.close()

        return jsonify({
            "success": True,
            "message": "Expense created successfully",
            "data": {
                "id": expense_id,
                "title": title, 
                "description": description,
                "amount": amount,
                "date": date_str,
                "category": category,
                "user_id": user_id
            }
        }), 201

    except sqlite3.IntegrityError:
        # likely invalid user_id because FK failed
        return jsonify({
            "success": False,
            "message": "Invalid user_id (user does not exist)",
            "data": None
        }), 400




#--------------Get expense by id--------------
@app.get("/api/expenses/<int:expense_id>")
def get_expense_by_id(expense_id):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, title, description, amount, date, category, user_id
        FROM expenses
        WHERE id = ?
        """,
        (expense_id,)
    )

    row = cursor.fetchone()
    conn.close()

    if row is None:
        return jsonify({
            "success": False,
            "message": "Expense not found",
            "data": None
        }), 404

    expense = {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "amount": row["amount"],
        "date": row["date"],
        "category": row["category"],
        "user_id": row["user_id"]
    }

    return jsonify({
        "success": True,
        "message": "Expense retrieved successfully",
        "data": expense
    }), 200

#------Delete expense by id--------
@app.delete("/api/expenses/<int:expense_id>")
def delete_expense(expense_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM expenses WHERE id = ?",
        (expense_id,)
    )

    conn.commit()
    deleted = cursor.rowcount  # how many rows were affected
    conn.close()

    if deleted == 0:
        return jsonify({
            "success": False,
            "message": "Expense not found",
            "data": None
        }), 404

    return jsonify({
        "success": True,
        "message": f"Expense {expense_id} deleted successfully",
        "data": {
            "deleted_id": expense_id
        }
    }), 200


#---------Update expense by id----------
@app.put("/api/expenses/<int:expense_id>")
def update_expense(expense_id):
    data = request.get_json() or {}

    title = data.get("title")
    description = data.get("description")
    amount = data.get("amount")
    category = data.get("category")

    # Basic validation
    if not title or not description or amount is None or not category:
        return jsonify({
            "success": False,
            "message": "title, description, amount, and category are required",
            "data": None
        }), 400

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE expenses
        SET title = ?, description = ?, amount = ?, category = ?
        WHERE id = ?
        """,
        (title, description, amount, category, expense_id)
    )

    conn.commit()
    updated = cursor.rowcount
    conn.close()

    if updated == 0:
        return jsonify({
            "success": False,
            "message": "Expense not found",
            "data": None
        }), 404

    return jsonify({
        "success": True,
        "message": "Expense updated successfully",
        "data": {
            "id": expense_id,
            "title": title,
            "description": description,
            "amount": amount,
            "category": category
        }
    }), 200


# -------- get all expenses -----
@app.get("/api/expenses")
def get_expenses():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # allows column access by name
    cursor = conn.cursor()

    cursor.execute("""
        SELECT 
            id,
            title,
            description,
            amount,
            date,
            category,
            user_id
        FROM expenses
        ORDER BY date DESC
    """)

    rows = cursor.fetchall()
    conn.close()

    expenses = []
    for row in rows:
        expenses.append({
            "id": row["id"],
            "title": row["title"],
            "description": row["description"],
            "amount": row["amount"],
            "date": row["date"],
            "category": row["category"],
            "user_id": row["user_id"]
        })

    return jsonify({
        "success": True,
        "message": "Expenses retrieved successfully",
        "data": expenses
    }), 200


# Frontend
@app.get("/")
def home():
    return render_template("home.html")

@app.get("/about")
def about():
    return render_template("about.html")

@app.get("/contact")
def about():
    return render_template("contact.html")

@app.get("/login")
def about():
    return render_template("login.html")

@app.get("/macros")
def macros():
    return render_template("macros.html")


# ------------------------
# App Entry Point
# ------------------------
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
