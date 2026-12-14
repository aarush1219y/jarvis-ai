import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from google import genai

app = Flask(__name__)
CORS(app)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

@app.route("/")
def home():
    return send_from_directory(".", "index.html")

@app.route("/chat", methods=["POST"])
def chat():
    if not client:
        return jsonify({"error": "GEMINI_API_KEY is not set in Render Environment."}), 500

    try:
        data = request.get_json(silent=True) or {}
        user_message = (data.get("message") or "").strip()
        if not user_message:
            return jsonify({"error": "Empty message"}), 400

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=(
                "You are JARVIS, a helpful AI assistant created by Kattackwal. "
                "Reply naturally in the user's language (Hindi, Hinglish, or English).\n\n"
                f"User: {user_message}"
            ),
        )
        return jsonify({"reply": response.text or "No response generated."})
    except Exception as e:
        print("Gemini error:", e)
        return jsonify({"error": f"AI error: {str(e)}"}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
