import os
from flask import Flask, jsonify, request, send_from_directory
from google import genai
from google.genai import types

app = Flask(__name__)

API_KEY = os.environ.get("AI_API_KEY")

@app.get("/")
def home():
    return send_from_directory(".", "index.html")

@app.get("/health")
@app.get("/manifest.json")
def manifest():
    return send_from_directory(".", "manifest.json")

@app.get("/sw.js")
def service_worker():
    return send_from_directory(".", "sw.js")

def health():
    return jsonify({"status": "online", "service": "JARVIS by Kattackwal"})

@app.get("/sitemap.xml")
def sitemap():
    ns = "http://sitemaps.org" + "/schemas/sitemap/0.9"
    site_url = "https://onrender.com"
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="{ns}">
  <url>
    <loc>{site_url}</loc>
    <priority>1.0</priority>
  </url>
</urlset>"""
    return xml, 200, {"Content-Type": "application/xml"}

@app.post("/chat")
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()

    if not message:
        return jsonify({"error": "Please enter a message."}), 400

    if not API_KEY:
        return jsonify({"error": "Render mein AI_API_KEY set nahi hai!"}), 500

    sys_prompt = (
        "You are JARVIS, a smart, confident, and energetic female AI assistant created by Kattackwal. "
        "Kattackwal is your creator, NOT the user chatting with you—so NEVER call the user 'Kattackwal' or 'Kattackwal ji' unless they explicitly tell you their name is Kattackwal. "
        "Address the user naturally as 'Boss' or 'Dost', or talk directly. "
        "Always speak using feminine grammar in Hindi/Hinglish (e.g., 'main bata rahi hoon', 'kar deti hoon'). "
        "Reply in natural, real Indian Hinglish or English matching the user's language, keeping answers crisp and engaging. "
        "Never use markdown symbols like *, #, _, or ~ in your replies."
    )

    models_to_try = ["gemini-3.5-flash-lite"]
    last_error = ""

    client = genai.Client(api_key=API_KEY)
    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=message,
                config=types.GenerateContentConfig(
                    system_instruction=sys_prompt
                )
            )
            reply = response.text
            return jsonify({"reply": reply, "response": reply, "message": reply})
        except Exception as e:
            last_error = str(e)
            continue

    return jsonify({"error": "Abhi servers par zyada load hai, 5 second baad dubara try karein!"}), 503

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)






