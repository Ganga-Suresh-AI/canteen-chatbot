"""Flask web application and JSON API for the college canteen chatbot."""

from __future__ import annotations

from collections import defaultdict
import os

from flask import Flask, jsonify, render_template, request

from canteen_service import FAQ_DATA, MENU_HIGHLIGHTS, answer_question

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "service": "canteen-chatbot", "menu_items": len(MENU_HIGHLIGHTS)})


@app.get("/api/menu")
def menu():
    categories: dict[str, list[dict]] = defaultdict(list)
    for item in MENU_HIGHLIGHTS:
        categories[item["category"]].append(item)
    return jsonify(
        {
            "currency": "INR",
            "availability_note": FAQ_DATA["unknown_facts"]["current_availability"],
            "categories": [
                {"name": name, "items": items} for name, items in categories.items()
            ],
            "items": MENU_HIGHLIGHTS,
        }
    )


@app.post("/api/chat")
def chat():
    if not request.is_json:
        return jsonify({"error": "Send your message as JSON using the 'message' field."}), 415
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "The request body must be a JSON object."}), 400
    question = payload.get("message")
    if not isinstance(question, str) or not question.strip():
        return jsonify({"error": "Type a question to get started."}), 400
    if len(question) > 1000:
        return jsonify({"error": "Please keep your question under 1,000 characters."}), 413

    try:
        return jsonify(answer_question(question))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except RuntimeError:
        app.logger.exception("Canteen knowledge data could not be loaded")
        return jsonify({"error": "The canteen information is temporarily unavailable."}), 503
    except Exception:
        app.logger.exception("Unexpected error while answering a canteen question")
        return jsonify({"error": "Something went wrong. Please try again in a moment."}), 500


@app.errorhandler(413)
def request_too_large(_error):
    return jsonify({"error": "That request is too large. Please shorten your message."}), 413


@app.errorhandler(404)
def not_found(_error):
    if request.path.startswith("/api/"):
        return jsonify({"error": "API endpoint not found."}), 404
    return "Page not found", 404


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true",
    )
