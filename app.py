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
    style = (data.get("style") or "hinglish").lower()
    if not text:
        return jsonify({"error": "No text"}), 400

    # Real Indian Lady Voices
    if style == "english":
        neural_voice = "en-IN-NeerjaNeural"
        rate = "+0%"
        pitch = "+0Hz"
    elif style == "haryanvi":
        neural_voice = "hi-IN-SwaraNeural"
        rate = "-2%"
        pitch = "+1Hz"
    else:
        neural_voice = "hi-IN-SwaraNeural"
        rate = "+0%"
        pitch = "+1Hz"

    async def generate_voice():
        communicate = edge_tts.Communicate(
            text=text,
            voice=neural_voice,
            rate=rate,
            pitch=pitch
        )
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
    style = (data.get("style") or "hinglish").lower()

    if not message:
        return jsonify({"error": "Please enter a message."}), 400
    if not API_KEY:
        return jsonify({"error": "Render mein AI_API_KEY set nahi hai!"}), 500

    style_rules = {
        "hinglish": (
            "Write your reply in natural Indian Hindi Devanagari script mixed with common English words written in Hindi script "
            "(for example: 'हाँ बॉस, मैं अभी चेक करके बताती हूँ' or 'बिल्कुल, ये काम अभी हो जाएगा'). "
            "Writing in Devanagari ensures a 100% authentic Indian accent without foreign pronunciation."
        ),
        "hindi": (
            "Write your reply in clean, sweet, natural spoken Hindi using Devanagari script "
            "(for example: 'नमस्ते जी, बताइए मैं आपकी क्या सहायता कर सकती हूँ?')."
        ),
        "english": (
            "Write your reply in warm, natural Indian English (for example: 'Sure Boss, let me help you with that right away')."
        ),
        "haryanvi": (
            "Speak in 100% authentic, sweet, and respectful Haryanvi dialect written ONLY in Devanagari script so it sounds real! "
            "Use genuine Haryanvi grammar and words like: 'के हाल सै जी', 'बताओ के काम सै', 'म्हारा', 'थारा', 'घणा बढ़िया', 'इब कर द्यूंगी', 'कोनी', 'सै', 'अर'. "
            "Example tone: 'राम-राम जी! बताओ के सेवा करूँ थारी? इब चुटकी में काम कर द्यूंगी।' "
            "Never speak standard Hindi or English in this mode—keep it pure, natural Haryanvi."
        )
    }
    chosen_style = style_rules.get(style, style_rules["hinglish"])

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
                    "You are JARVIS (ARIA-9), a smart, warm, and confident Indian lady AI assistant created by Kattackwal. "
                    "Kattackwal is your creator, NOT the user chatting with you—so NEVER call the user 'Kattackwal' unless they tell you their name. "
                    "Address the user respectfully as 'Boss' or 'जी'. "
                    "Always speak using feminine grammar (e.g., 'करती हूँ', 'बताती हूँ', 'कर द्यूंगी'). "
                    f"{chosen_style} "
                    "Keep sentences short, natural, and conversational like a real human woman speaking. "
                    "Never use markdown symbols like *, #, _, ~, or emojis in your replies."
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

