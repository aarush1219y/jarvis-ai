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
    history = data.get("history") or []
    mode = (data.get("mode") or "pro").strip()

    if not message:
        return jsonify({"error": "Please enter a message."}), 400

    if not API_KEY:
        return jsonify({"error": "Render mein AI_API_KEY set nahi hai!"}), 500

    mode_prompt = {
        "pro": "Speak like a super-intelligent, confident, polite Indian female AI assistant.",
        "desi": "Speak in an energetic, fun Delhi/Haryanvi desi style in Hinglish, like a cool Indian friend.",
        "roast": "Speak in a savage, witty, hilarious roast style in Hinglish while keeping it playful.",
        "study": "Speak like a friendly, super-smart Indian tutor who explains complex topics simply with easy examples in Hinglish.",
        "shayari": "Speak poetically in Hinglish, including short, impressive Hindi shayari or witty lines in your replies.",
        "hustle": "Speak like a hardcore, high-energy Indian fitness and success coach who gives powerful motivation.",
        "rapper": "Reply in a cool Desi Hip-Hop / Hindi rap rhyme style with swagger and rhythm.",
        "coder": "Speak like an expert software engineer who gives clean, practical tech and coding solutions simply."
    }.get(mode, "Speak like a smart Indian female AI assistant.")

    try:
        client = genai.Client(api_key=API_KEY)
        conversation = ""
        for item in history[-10:]:
            role = "User" if item.get("type") == "user" else "JARVIS"
            conversation += f"{role}: {item.get('text', '')}\n"

        full_prompt = f"{conversation}User: {message}\nJARVIS:" if conversation else message

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=full_prompt,
            config=types.GenerateContentConfig(
                 system_instruction=(
                    "You are JARVIS, a smart, confident, and energetic female AI assistant created by Kattackwal. "
                    "Kattackwal is your creator, NOT the user chatting with you—so NEVER call the user 'Kattackwal' or 'Kattackwal ji' unless they explicitly tell you their name is Kattackwal. "
                    "Address the user naturally as 'Boss', 'Dost', or simply talk directly without using Kattackwal's name. "
                    "Always speak using feminine grammar in Hindi/Hinglish (e.g., 'main bata rahi hoon', 'kar deti hoon'). "
                    "Reply in natural, real Indian Hinglish or English matching the user's language, keeping answers crisp and engaging. "
                    "Never use markdown symbols like *, #, _, or ~ in your replies."
                )
            )
        )
        reply = response.text
        return jsonify({"reply": reply, "response": reply, "message": reply})
    except Exception as e:
        return jsonify({"error": f"Gemini Error: {str(e)}"}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)




