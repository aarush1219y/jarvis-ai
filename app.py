import os
import requests
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__)

# Render ke Environment Variables se API Key lega
API_KEY = os.environ.get("AI_API_KEY")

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

    if not API_KEY:
        return jsonify({"error": "Render mein AI_API_KEY set nahi hai!"}), 500

    # Google Gemini Official REST API Endpoint
    url = f"https://googleapis.com{API_KEY}"
    
    headers = {
        "Content-Type": "application/json"
    }
    
    payload = {
        "system_instruction": {
            "parts": [
                {"text": "You are JARVIS, a smart AI assistant created by Kattackwal. Reply clearly in Hindi, Hinglish, or English matching the user's language."}
            ]
        },
        "contents": [
            {
                "parts": [
                    {"text": message}
                ]
            }
        ]
    }


