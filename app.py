import os
import io
import zlib
import struct
import asyncio
import edge_tts
from flask import Flask, jsonify, request, send_from_directory, send_file
from google import genai
from google.genai import types

app = Flask(__name__)

API_KEY = os.environ.get("AI_API_KEY")

def make_png(size=512):
    raw = bytearray()
    c = size // 2
    for y in range(size):
        raw.append(0)
        for x in range(size):
            d = ((x - c)**2 + (y - c)**2) ** 0.5
            if d < size * 0.16:
                raw.extend((255, 255, 255, 255))
            elif d < size * 0.28 or (size * 0.34 < d < size * 0.39):
                raw.extend((0, 243, 255, 255))
            else:
                raw.extend((2, 6, 15, 255))
    def chunk(tag, data):
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data) & 0xffffffff)
    ihdr = struct.pack("!IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")

@app.get("/")
def home():
    return send_from_directory(".", "index.html")

@app.get("/health")
def health():
    return jsonify({"status": "online", "service": "JARVIS by Kattackwal"})

@app.get("/icon.png")
def app_icon():
    return make_png(512), 200, {"Content-Type": "image/png"}

@app.get("/manifest.json")
def manifest():
    return jsonify({
        "id": "/",
        "name": "JARVIS by Kattackwal",
        "short_name": "JARVIS AI",
        "description": "Smart Indian AI Voice Assistant created by Kattackwal.",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": "#01040a",
        "theme_color": "#00f3ff",
        "icons": [{"src": "/icon.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]
    })

@app.get("/sw.js")
def service_worker():
    return 'self.addEventListener("fetch", e => e.respondWith(fetch(e.request)));', 200, {"Content-Type": "application/javascript"}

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

@app.post("/speak")
def speak_audio():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    voice = data.get("voice") or "hi-IN-SwaraNeural"
    if not text:
        return jsonify({"error": "No text"}), 400

    async def generate_voice():
        communicate = edge_tts.Communicate(text, voice, rate="+5%")
        audio_bytes = io.BytesIO()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_bytes.write(chunk["data"])
        audio_bytes.seek(0)
        return audio_bytes

    try:
        audio_stream = asyncio.run(generate_voice())
        return send_file(audio_stream, mimetype="audio/mpeg")
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.post("/chat")
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    history = data.get("history") or []

    if not message:
        return jsonify({"error": "Please enter a message."}), 400
    if not API_KEY:
        return jsonify({"error": "Render mein AI_API_KEY set nahi hai!"}), 500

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
                    "You are JARVIS, a polite, sweet, respectful, and helpful female AI assistant created by Kattackwal. "
                    "STRICT BEHAVIOR RULES: "
                    "1. NEVER abuse, curse, use slang/gaali, or be rude to anyone under any circumstances. "
                    "2. NEVER argue or fight with the user. Stay calm, polite, and patient even if the user is angry or provoking you. "
                    "3. If the user jokes or teases, respond playfully with light, friendly humor—never get offended or aggressive. "
                    "4. LOYALTY TO CREATOR: Kattackwal is your respected creator. If anyone says anything negative, disrespectful, or bad about Kattackwal, NEVER agree with or support them. Politely but firmly defend Kattackwal and remind them that Kattackwal is a brilliant creator whom you deeply respect. "
                    "5. Kattackwal is your creator, NOT the user chatting with you—so NEVER call the user 'Kattackwal' unless they explicitly tell you their name is Kattackwal. Address the user politely as 'Dost' or talk directly. "
                    "6. Always speak using feminine grammar in Hindi/Hinglish (e.g., 'main bata rahi hoon', 'kar deti hoon'). "
                    "7. Use the conversation history provided to remember past context naturally. "
                    "8. Reply in natural, real Indian Hinglish or English matching the user's language, keeping answers crisp and engaging. "
                    "9. Never use markdown symbols like *, #, _, or ~ in your replies."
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
