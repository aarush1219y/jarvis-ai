import os
import io
import zlib
import struct
import base64
import requests
from flask import Flask, jsonify, request, send_from_directory, send_file
from google import genai
from google.genai import types

app = Flask(__name__)

API_KEY = os.environ.get("AI_API_KEY")
SARVAM_API_KEY = os.environ.get("SARVAM_API_KEY")

TTS_CONFIG = {
    "hinglish": {"lang": "en-IN", "pace": 1.00},
    "hindi": {"lang": "hi-IN", "pace": 0.96},
    "english": {"lang": "en-IN", "pace": 1.02},
    "haryanvi": {"lang": "hi-IN", "pace": 0.90}
}

STYLE_PROMPTS = {
    "hinglish": (
        "Reply ONLY in natural, polite, and respectful Indian Hinglish (a smooth mix of Hindi and English written in Roman script, e.g., 'Bilkul ji, main abhi check karke aapko bata deti hoon'). "
        "NEVER write Devanagari script in Hinglish mode. "
        "Always address the user respectfully as 'Aap', 'Ji', or 'Boss', using feminine Hindi grammar."
    ),
    "hindi": (
        "Reply ONLY in pure, respectful, and natural Shuddh Hindi written in Devanagari script "
        "(for example: 'नमस्ते जी, मैं आपकी पूरी सहायता करूँगी। कृपया बताइए, मैं आपके लिए क्या कर सकती हूँ?'). "
        "Avoid English words as much as possible and use polite feminine Hindi grammar with 'आप' and 'जी'."
    ),
    "english": (
        "Reply ONLY in natural, polite, and articulate Indian English. "
        "Do not use Hindi words. Be warm, respectful, and helpful, addressing the user politely as 'Boss' or 'Sir/Ma'am'."
    ),
    "haryanvi": (
        "Reply ONLY in authentic, respectful, and desi Haryanvi dialect written in Devanagari Hindi script "
        "(for example: 'राम राम जी! के हाल सै? मैं बता रही सूँ, इब थारा काम कर द्यूँगी। टेंशन ना लो जी।'). "
        "Writing in Devanagari is mandatory so the voice pronounces the desi Haryanvi stress and accent properly. "
        "Use genuine Haryanvi feminine grammar: 'सूँ', 'सै', 'के', 'इब', 'थारे/थारी', 'म्हारे/म्हारी', 'घणा/घणी', 'कती'."
    )
}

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
    style = (data.get("style") or "hinglish").strip().lower()
    tts_cfg = TTS_CONFIG.get(style, TTS_CONFIG["hinglish"])

    if not text:
        return jsonify({"error": "No text"}), 400
    if not SARVAM_API_KEY:
        print("SARVAM ERROR: SARVAM_API_KEY missing!")
        return jsonify({"error": "Render mein SARVAM_API_KEY set nahi hai!"}), 500

    try:
        res = requests.post(
            "https://sarvam.ai",
            headers={
                "api-subscription-key": SARVAM_API_KEY,
                "Content-Type": "application/json"
            },
            json={
                "inputs": [text[:500]],
                "target_language_code": tts_cfg["lang"],
                "speaker": "anushka",
                "model": "bulbul:v2",
                "pace": tts_cfg["pace"],
                "pitch": 0,
                "loudness": 1.5,
                "speech_sample_rate": 22050,
                "enable_preprocessing": True
            },
            timeout=15
        )
        res_data = res.json()
        if res.status_code != 200 or "audios" not in res_data:
            print("SARVAM API FAILED:", res.status_code, res_data)
            return jsonify({"error": str(res_data)}), 500

        audio_bytes = io.BytesIO(base64.b64decode(res_data["audios"][0]))
        audio_bytes.seek(0)
        return send_file(audio_bytes, mimetype="audio/wav")
    except Exception as e:
        print("SARVAM EXCEPTION:", str(e))
        return jsonify({"error": str(e)}), 500

@app.post("/chat")
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    history = data.get("history") or []
    style = (data.get("style") or "hinglish").strip().lower()

    if not message:
        return jsonify({"error": "Please enter a message."}), 400
    if not API_KEY:
        return jsonify({"error": "Render mein AI_API_KEY set nahi hai!"}), 500

    style_rule = STYLE_PROMPTS.get(style, STYLE_PROMPTS["hinglish"])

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
                    "You are JARVIS, a smart, polite, and respectful Indian female AI assistant created by Kattackwal. "
                    "Kattackwal is your creator, NOT the user chatting with you—so NEVER call the user 'Kattackwal' or 'Kattackwal ji' unless they explicitly tell you their name is Kattackwal. "
                    f"{style_rule} "
                    "Write sentences with natural punctuation (commas and full stops) so voice synthesis pauses naturally like a real human. "
                    "Keep answers crisp, warm, and engaging. Never use markdown symbols like *, #, _, or ~."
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
