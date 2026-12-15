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

    # --- API CONFIGURATION (Apni API ke hisaab se yahan URL aur Model rakhein) ---
    # Groq ke liye: "https://groq.com" (Model: "llama-3.3-70b-versatile")
    # OpenAI ke liye: "https://openai.com" (Model: "gpt-4o-mini")
    # OpenRouter ke liye: "https://openrouter.ai" (Model: "openai/gpt-4o-mini")
    # Gemini ke liye: "https://googleapis.com" (Model: "gemini-2.5-flash")
    
    url = "https://groq.com"
    model_name = "llama-3.3-70b-versatile"

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model_name,
        "messages": [
            {"role": "system", "content": "You are JARVIS, a smart AI assistant created by Kattackwal."},
            {"role": "user", "content": message}
        ]
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        result = response.json()
        
        if response.status_code != 200:
            error_msg = result.get("error", {}).get("message", "API Error")
            return jsonify({"error": error_msg}), response.status_code

        reply = result["choices"][0]["message"]["content"]
        # Frontend ke hisaab se 'reply' aur 'response' dono keys bhej rahe hain taaki koi error na aaye
        return jsonify({"reply": reply, "response": reply})
        
    except Exception as e:
        return jsonify({"error": f"Server Error: {str(e)}"}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)


