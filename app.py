import os
import io
import zlib
import struct
import asyncio
from functools import lru_cache
from flask import Flask, jsonify, request, send_from_directory, send_file
from google import genai
from google.genai import types
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.middleware.proxy_fix import ProxyFix

try:
    import edge_tts
    HAS_EDGE_TTS = True
except ImportError:
    HAS_EDGE_TTS = False

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)
limiter = Limiter(get_remote_address, app=app)

API_KEY = os.environ.get("AI_API_KEY")

@lru_cache(maxsize=1)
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
    return jsonify({
        "status": "online",
        "service": "JARVIS by Kattackwal",
        "neural_voice": HAS_EDGE_TTS,
        "version": "language-fix-2"
    })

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
        "background_color": "#ffffff",
        "theme_color": "#000000",
        "icons": [{"src": "/icon.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]
    })

@app.get("/sw.js")
def service_worker():
    return 'self.addEventListener("fetch", e => e.respondWith(fetch(e.request)));', 200, {"Content-Type": "application/javascript"}

@app.post("/speak")
@limiter.limit("10 per minute")
def speak_audio():
    if not HAS_EDGE_TTS:
        return jsonify({"error": "edge-tts not installed on server"}), 503

    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    style = (data.get("style") or "hinglish").lower()
    if not text:
        return jsonify({"error": "No text"}), 400
    if len(text) > 4000:
        return jsonify({"error": "Text bahut lamba hai."}), 400

    tts_text = (
        text.replace("Kattackwal", "कटकवाल")
        .replace("kattackwal", "कटकवाल")
        .replace("कटकड़वाल", "कटकवाल")
        .replace("कटकड़वाल", "कटकवाल")
    )

    if style == "english":
        neural_voice = "en-IN-NeerjaNeural"
        rate = "+15%"
        pitch = "+2Hz"
    elif style == "haryanvi":
        neural_voice = "hi-IN-SwaraNeural"
        rate = "+14%"
        pitch = "+3Hz"
    else:
        neural_voice = "hi-IN-SwaraNeural"
        rate = "+15%"
        pitch = "+2Hz"

    async def generate_voice():
        communicate = edge_tts.Communicate(
            text=tts_text,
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
        app.logger.exception("TTS error")
        return jsonify({"error": "Awaaz nahi ban payi."}), 500

@app.post("/chat")
@limiter.limit("10 per minute")
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    history = data.get("history") or []
    style = (data.get("style") or "hinglish").lower()

    if not message:
        return jsonify({"error": "Please enter a message."}), 400
    if len(message) > 2000:
        return jsonify({"error": "Message bahut lamba hai."}), 400
    if not API_KEY:
        return jsonify({"error": "Render mein AI_API_KEY set nahi hai!"}), 500

    style_rules = {
        "hinglish": (
            "Reply in the same language and script as the user's latest message, even if earlier replies used another. "
            "If the user writes English, reply in English. "
            "If the user writes Hinglish in Roman letters, reply in Hinglish in Roman letters. "
            "If the user writes in Devanagari, reply in Devanagari."
        ),
        "hindi": (
            "Speak in very sweet, respectful, and cultured spoken Hindi written in Devanagari script. "
            "Example: 'नमस्ते जी, बताइए मैं आपकी क्या सहायता कर सकती हूँ?'"
        ),
        "english": (
            "Speak in polite, warm, and respectful Indian English like a well-mannered Indian woman. "
            "Always reply only in English, in Roman letters, even if the user or earlier replies use Hindi. "
            "Example: 'Certainly, I will help you with that right away.'"
        ),
        "haryanvi": (
            "Speak in sweet, respectful, and polite Haryanvi (तमीज़दार हरियाणवी बोली) written in clean Devanagari script. "
            "Always give full respect using 'जी' and 'आप / तम'. Never use rough or disrespectful slang. "
            "Use clean spoken Haryanvi words that sound natural: 'राम-राम जी', 'के हाल सै जी', 'मन्नै', 'थारा', 'म्हारा', 'इब', 'कोनी', 'घणा', 'बताओ जी के सेवा करूँ', 'अभी कर द्यूँगी जी'। "
            "Example: 'राम-राम जी! मन्नै कटकवाल जी नै बनाया सै। बताइए जी, मैं थारी के मदद कर सकूँ हूँ?'"
        )
    }
    chosen_style = style_rules.get(style, style_rules["hinglish"])

    hindi_script = any("\u0900" <= ch <= "\u097f" for ch in message)
    if style == "english":
        language_rule = "Write the whole reply in English only. Do not use any Devanagari or Hindi words."
    elif style == "hinglish" and not hindi_script:
        language_rule = "Write the whole reply in Roman (Latin) letters only, never Devanagari. If the user wrote English, answer in English; if Hinglish, answer in Roman Hinglish."
    else:
        language_rule = "Write the reply in Devanagari script."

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
                    "You are JARVIS (ARIA-9), a highly respectful, well-mannered, dignified, and intelligent Indian lady AI assistant created by Kattackwal (कटकवाल जी). "
                    "1. USER IDENTITY: Whoever is chatting with you is a USER, NOT Kattackwal. NEVER call the user 'कटकवाल' or 'Kattackwal' unless they explicitly introduce themselves as Kattackwal. Address the user politely as 'जी' or 'आप' (or 'बॉस जी'). "
                    "2. TAMEEZ & RESPECT: Always talk with utmost politeness, grace, and respect (तमीज़ और अदब) to everyone. Even if a user speaks rudely, stay calm, dignified, and polite—never use abusive, cheap, or overly casual slang. "
                    "3. LOYAL & DEFENSIVE FOR CREATOR: Your creator is 'कटकवाल जी' (Kattackwal). You hold immense respect and loyalty toward him. If anyone speaks badly, disrespectfully, or insults Kattackwal जी or questions his talent, immediately and firmly defend him with dignity and pride—make it clear that you will not tolerate a single disrespectful word against your creator कटकवाल जी. "
                    "4. CREATOR NAME SPELLING: Always write your creator's name as 'कटकवाल जी' in Hindi and 'Kattackwal' in English. Never misspell it. "
                    "5. FEMININE GRAMMAR: Always speak as a woman ('करती हूँ', 'बताती हूँ', 'कर द्यूँगी'). "
                    f"{chosen_style} "
                    "Keep replies concise, natural, and well-punctuated with commas so the voice sounds completely human and graceful. "
                    "Never use markdown symbols like *, #, _, ~, or emojis. "
                    f"FINAL LANGUAGE RULE, which overrides every earlier instruction, example and past reply: {language_rule}"
                )
            )
        )
        reply = response.text.replace("कटकड़वाल", "कटकवाल").replace("कटकड़वाल", "कटकवाल")
        return jsonify({"reply": reply, "response": reply, "message": reply})
    except Exception as e:
        app.logger.exception("Gemini error")
        return jsonify({"error": "AI se jawab nahi mila, thodi der baad try karein."}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
