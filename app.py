# app.py
# Personal Finance Tracker with Login – Review 2
# Made by: [Your Name] | Roll No: XX | Oct 27, 2025

from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file
import sqlite3
from datetime import datetime
import csv
import os

app = Flask(__name__)
app.secret_key = "my_super_secret_key_123"
DB_NAME = "finance_tracker.db"

# -------------------------------------------------
# Initialize DB + Create Tables
# -------------------------------------------------
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    
    # Entries table
    c.execute('''
        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            date TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            note TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Default user (username: admin, password: 123)
    c.execute("INSERT OR IGNORE INTO users (username, password) VALUES (?, ?)", ("admin", "123"))
    
    conn.commit()
    conn.close()

# -------------------------------------------------
# Login Page
# -------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("SELECT id, username FROM users WHERE username = ? AND password = ?", (username, password))
        user = c.fetchone()
        conn.close()
        
        if user:
            session["user_id"] = user[0]
            session["username"] = user[1]
            flash(f"Welcome, {user[1]}!", "success")
            return redirect(url_for("home"))
        else:
            flash("Wrong username or password!", "error")
    
    return render_template("login.html")

# -------------------------------------------------
# Logout
# -------------------------------------------------
@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out!", "success")
    return redirect(url_for("login"))

# -------------------------------------------------
# Check Login Decorator
# -------------------------------------------------
def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first!", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

# -------------------------------------------------
# Home Page (Add + Recent)
# -------------------------------------------------
@app.route("/", methods=["GET", "POST"])
@login_required
def home():
    user_id = session["user_id"]
    
    if request.method == "POST":
        try:
            amount = float(request.form["amount"])
            date = request.form["date"] or datetime.now().strftime("%Y-%m-%d")
            category = request.form["category"].strip() or "Other"
            note = request.form["note"].strip()

            conn = sqlite3.connect(DB_NAME)
            c = conn.cursor()
            c.execute("INSERT INTO entries (user_id, date, amount, category, note) VALUES (?, ?, ?, ?, ?)",
                      (user_id, date, amount, category, note))
            conn.commit()
            conn.close()
            flash("Entry added!", "success")
        except:
            flash("Invalid amount!", "error")
        return redirect(url_for("home"))

    # Show recent 5 entries
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM entries WHERE user_id = ? ORDER BY date DESC LIMIT 5", (user_id,))
    recent = c.fetchall()
    conn.close()
    return render_template("index.html", recent=recent, today=datetime.now().strftime("%Y-%m-%d"))

# -------------------------------------------------
# All Entries
# -------------------------------------------------
@app.route("/all")
@login_required
def all_entries():
    user_id = session["user_id"]
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM entries WHERE user_id = ? ORDER BY date DESC", (user_id,))
    entries = c.fetchall()
    conn.close()
    return render_template("entries.html", entries=entries)

# -------------------------------------------------
# Summary
# -------------------------------------------------
@app.route("/summary")
@login_required
def summary():
    user_id = session["user_id"]
    month = request.args.get("month", datetime.now().strftime("%Y-%m"))
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    c.execute("SELECT SUM(amount) FROM entries WHERE user_id = ? AND date LIKE ? AND amount >= 0", (user_id, f"{month}%"))
    income = c.fetchone()[0] or 0
    c.execute("SELECT SUM(amount) FROM entries WHERE user_id = ? AND date LIKE ? AND amount < 0", (user_id, f"{month}%"))
    expense = abs(c.fetchone()[0] or 0)
    net = income - expense

    c.execute("SELECT category, SUM(amount) FROM entries WHERE user_id = ? AND date LIKE ? GROUP BY category", (user_id, f"{month}%"))
    cats = c.fetchall()
    conn.close()

    return render_template("summary.html", month=month, income=income, expense=expense, net=net, cats=cats)

# -------------------------------------------------
# Export CSV
# -------------------------------------------------
@app.route("/export")
@login_required
def export():
    user_id = session["user_id"]
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, date, amount, category, note FROM entries WHERE user_id = ?", (user_id,))
    rows = c.fetchall()
    conn.close()

    with open("my_finance.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["ID", "Date", "Amount", "Category", "Note"])
        writer.writerows(rows)

    return send_file("my_finance.csv", as_attachment=True)

# -------------------------------------------------
# Run App
# -------------------------------------------------
if __name__ == "__main__":
    init_db()
    print("Starting Finance Tracker Web App...")
    print("Login: http://127.0.0.1:5000/login")
    print("Username: admin | Password: 123")
    app.run(debug=True)