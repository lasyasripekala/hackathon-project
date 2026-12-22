"""
app.py — The Flask Backend Server for SMART CAMPUS AI

Think of this file as the "waiter" connecting:
- The student's browser (templates/index.html, static/style.css, static/script.js)
- The matching brain (retrieval.py)
- The saved feedback file (feedback.json)
"""

from datetime import datetime, timezone
import json
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from retrieval import CampusRetriever

# Create the Flask web application
app = Flask(__name__)

# Save feedback in the same folder as app.py
BASE_DIR = Path(__file__).resolve().parent
FEEDBACK_PATH = BASE_DIR / "feedback.json"

# Load the chatbot matching engine once when the server starts
retriever = CampusRetriever()
print(f"[SMART CAMPUS AI] {retriever.status_message}")


def save_feedback(entry):
    """Append one student feedback entry to feedback.json safely."""
    existing = []

    if FEEDBACK_PATH.exists():
        try:
            with open(FEEDBACK_PATH, "r", encoding="utf-8") as file:
                data = json.load(file)
                if isinstance(data, list):
                    existing = data
        except (json.JSONDecodeError, OSError):
            existing = []

    existing.append(entry)

    with open(FEEDBACK_PATH, "w", encoding="utf-8") as file:
        json.dump(existing, file, indent=2, ensure_ascii=False)


# Route 1: Show the main chatbot webpage
@app.route("/")
def home():
    """Render templates/index.html when someone visits the website."""
    return render_template(
        "index.html",
        engine_mode=retriever.mode,
        engine_status=retriever.status_message,
        faq_count=len(retriever.faqs),
    )


# Route 2: Receive a student's question and return the chatbot's answer
@app.route("/api/chat", methods=["POST"])
def chat():
    """Accept JSON {'message': '...'} and return the matched answer as JSON."""
    data = request.get_json(silent=True) or {}
    user_message = data.get("message", "")

    if not isinstance(user_message, str):
        return jsonify({"error": "Please send a valid text question."}), 400

    # Keep input to a safe, reasonable length
    user_message = user_message.strip()[:500]
    result = retriever.find_answer(user_message)
    return jsonify(result)


# Route 3: Collect student feedback (thumbs up / thumbs down + optional comment)
@app.route("/api/feedback", methods=["POST"])
def feedback():
    """Save feedback so the college team can improve future answers."""
    data = request.get_json(silent=True) or {}
    helpful = data.get("helpful")

    if not isinstance(helpful, bool):
        return jsonify({"error": "Feedback must include helpful: true or false."}), 400

    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "question": str(data.get("question", "")).strip()[:500],
        "answer": str(data.get("answer", "")).strip()[:1000],
        "faq_id": data.get("faq_id"),
        "helpful": helpful,
        "comment": str(data.get("comment", "")).strip()[:500],
    }

    save_feedback(entry)
    return jsonify({"status": "saved", "message": "Thank you for your feedback!"})


# Route 4: Simple status endpoint for checking the server health
@app.route("/api/status", methods=["GET"])
def status():
    """Return engine mode and FAQ count for debugging and demos."""
    return jsonify({
        "app": "SMART CAMPUS AI",
        "mode": retriever.mode,
        "status": retriever.status_message,
        "faq_count": len(retriever.faqs),
        "supported_languages": ["English (active)", "Telugu (planned)"],
    })


# Start the local web server when running: python app.py
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
