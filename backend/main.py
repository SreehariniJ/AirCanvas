from flask import Flask, request, jsonify
import sqlite3
import json
import os

app = Flask(__name__)

# ── Database Setup (Raw SQLite for max compatibility) ──
DB_PATH = "aircanvas.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS slides (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_name TEXT,
            slide_index INTEGER,
            text TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS strokes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slide_id INTEGER,
            points_json TEXT,
            color_bgr TEXT,
            thickness INTEGER,
            is_shape BOOLEAN,
            shape_type TEXT,
            FOREIGN KEY(slide_id) REFERENCES slides(id)
        )
    """)
    conn.commit()
    conn.close()

# Initialize DB on load
init_db()

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})

@app.route("/slides/", methods=["POST"])
def save_slide():
    """Save or update a slide using Flask for max stability on Python 3.13."""
    data = request.json
    if not data:
        return jsonify({"error": "No JSON payload"}), 400
    
    session_name = data.get("session_name")
    index = data.get("index")
    text = data.get("text", "")
    strokes = data.get("strokes", [])
    
    if not session_name or (index is None):
        return jsonify({"error": "Missing session_name or index"}), 400

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Check for existing
    cursor.execute("SELECT id FROM slides WHERE session_name = ? AND slide_index = ?", 
                   (session_name, index))
    row = cursor.fetchone()
    
    if row:
        slide_id = row[0]
        cursor.execute("UPDATE slides SET text = ? WHERE id = ?", (text, slide_id))
        cursor.execute("DELETE FROM strokes WHERE slide_id = ?", (slide_id,))
    else:
        cursor.execute("INSERT INTO slides (session_name, slide_index, text) VALUES (?, ?, ?)",
                       (session_name, index, text))
        slide_id = cursor.lastrowid

    for s in strokes:
        cursor.execute("""
            INSERT INTO strokes (slide_id, points_json, color_bgr, thickness, is_shape, shape_type)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (slide_id, s.get("points_json"), s.get("color_bgr"), s.get("thickness"), 
              s.get("is_shape", False), s.get("shape_type")))
    
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "id": slide_id})

@app.route("/slides/<session_name>", methods=["GET"])
def get_session_slides(session_name):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, slide_index, text FROM slides WHERE session_name = ?", (session_name,))
    slides = cursor.fetchall()
    
    result = []
    for s in slides:
        slide_id, index, text = s
        cursor.execute("SELECT points_json, color_bgr, thickness, is_shape, shape_type FROM strokes WHERE slide_id = ?", (slide_id,))
        strokes = []
        for st in cursor.fetchall():
            strokes.append({
                "points_json": st[0],
                "color_bgr": st[1],
                "thickness": st[2],
                "is_shape": bool(st[3]),
                "shape_type": st[4]
            })
        result.append({
            "index": index,
            "text": text,
            "strokes": strokes
        })
    conn.close()
    return jsonify(result)

if __name__ == "__main__":
    app.run(port=8000)
