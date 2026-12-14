import os
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__)

@app.get("/")
def home():
    return send_from_directory(".", "index.html")

@app.get("/health")
def health():
    return jsonify({"status": "online", "service": "JARVIS by Kattackwal"})

@app.post("/chat")
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"error": "Please enter a message."}), 400

    # AI provider intentionally not configured in this public starter.
    # Connect only a provider whose terms allow the intended audience.
    return jsonify({
        "error": "JARVIS cloud is online, but its AI engine has not been connected yet."
    }), 503

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
