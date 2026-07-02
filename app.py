"""
Rock Paper Scissors - Flask Backend
-------------------------------------
Handles game logic, score tracking, and match history using SQLite.

Endpoints:
  POST /api/play      -> play a round  { "choice": "rock" | "paper" | "scissors" }
  GET  /api/score      -> current session score
  GET  /api/history     -> last N rounds
  POST /api/reset      -> reset score + clear history

Run:
  pip install -r requirements.txt
  python app.py
Server runs on http://localhost:5000
"""

import random
import sqlite3
import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # allows the HTML frontend (opened as a file or different port) to call this API

DB_FILE = "rps.db"
CHOICES = ["rock", "paper", "scissors"]
BEATS = {"rock": "scissors", "paper": "rock", "scissors": "paper"}


# ------------------------- Database Setup -------------------------
def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rounds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_choice TEXT NOT NULL,
            cpu_choice TEXT NOT NULL,
            result TEXT NOT NULL,
            played_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


# ------------------------- Game Logic -------------------------
def decide_winner(user_choice: str, cpu_choice: str) -> str:
    if user_choice == cpu_choice:
        return "draw"
    if BEATS[user_choice] == cpu_choice:
        return "win"
    return "lose"


# ------------------------- Routes -------------------------
@app.route("/api/play", methods=["POST"])
def play():
    data = request.get_json(silent=True) or {}
    user_choice = data.get("choice", "").lower().strip()

    if user_choice not in CHOICES:
        return jsonify({
            "error": f"Invalid choice. Must be one of {CHOICES}"
        }), 400

    cpu_choice = random.choice(CHOICES)
    result = decide_winner(user_choice, cpu_choice)

    conn = get_db()
    conn.execute(
        "INSERT INTO rounds (user_choice, cpu_choice, result, played_at) VALUES (?, ?, ?, ?)",
        (user_choice, cpu_choice, result, datetime.datetime.now().isoformat())
    )
    conn.commit()

    row = conn.execute("""
        SELECT
            SUM(CASE WHEN result = 'win' THEN 1 ELSE 0 END) AS wins,
            SUM(CASE WHEN result = 'lose' THEN 1 ELSE 0 END) AS losses,
            SUM(CASE WHEN result = 'draw' THEN 1 ELSE 0 END) AS draws
        FROM rounds
    """).fetchone()
    conn.close()

    return jsonify({
        "user_choice": user_choice,
        "cpu_choice": cpu_choice,
        "result": result,          # "win" | "lose" | "draw"
        "score": {
            "you": row["wins"] or 0,
            "computer": row["losses"] or 0,
            "draws": row["draws"] or 0
        }
    })


@app.route("/api/score", methods=["GET"])
def score():
    conn = get_db()
    row = conn.execute("""
        SELECT
            SUM(CASE WHEN result = 'win' THEN 1 ELSE 0 END) AS wins,
            SUM(CASE WHEN result = 'lose' THEN 1 ELSE 0 END) AS losses,
            SUM(CASE WHEN result = 'draw' THEN 1 ELSE 0 END) AS draws
        FROM rounds
    """).fetchone()
    conn.close()

    return jsonify({
        "you": row["wins"] or 0,
        "computer": row["losses"] or 0,
        "draws": row["draws"] or 0
    })


@app.route("/api/history", methods=["GET"])
def history():
    limit = request.args.get("limit", default=20, type=int)
    conn = get_db()
    rows = conn.execute(
        "SELECT user_choice, cpu_choice, result, played_at FROM rounds ORDER BY id DESC LIMIT ?",
        (limit,)
    ).fetchall()
    conn.close()

    return jsonify([dict(r) for r in rows])


@app.route("/api/reset", methods=["POST"])
def reset():
    conn = get_db()
    conn.execute("DELETE FROM rounds")
    conn.commit()
    conn.close()
    return jsonify({"message": "Score and history cleared"})


@app.route("/", methods=["GET"])
def health():
    return jsonify({"status": "ok", "message": "RPS backend is running"})


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
