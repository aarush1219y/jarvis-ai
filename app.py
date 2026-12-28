import os
import io
import zlib
import struct
import asyncio
from flask import Flask, jsonify, request, send_from_directory, send_file
from google import genai
from google.genai import types

try:
    import edge_tts
    HAS_EDGE_TTS = True
except ImportError:
    HAS_EDGE_TTS = False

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
    return jsonify({
        "status": "online",
        "service": "JARVIS by Kattackwal",
        "neural_voice": HAS_EDGE_TTS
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
        "background_color": "#01040a",
        "theme_color": "#00f3ff",
        "icons": [{"src": "/icon.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]
    })

@app.get("/sw.js")
def service_worker():
    return 'self.addEventListener("fetch", e => e.respondWith(fetch(e.request)));', 200, {"Content-Type": "application/javascript"}

@app.post("/speak")
def speak_audio():
    if not HAS_EDGE_TTS:
        return jsonify({"error": "edge-tts not installed on server"}), 503

    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    style = (data.get("style") or "hinglish").lower()
    if not text:
        return jsonify({"error": "No text"}), 400

    # Real Human Indian Lady Voices & Fast Energetic Speed
    if style == "english":
        neural_voice = "en-IN-NeerjaNeural"
        rate = "+18%"
        pitch = "+2Hz"
    elif style == "haryanvi":
        neural_voice = "hi-IN-SwaraNeural"
        rate = "+20%"
        pitch = "+3Hz"
    else:
        neural_voice = "hi-IN-SwaraNeural"
        rate = "+18%"
        pitch = "+2Hz"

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
            "Speak like a real, warm, confident Indian woman from Delhi/NCR. "
            "Write EVERY word in Hindi Devanagari script (including common English words like 'बॉस', 'चेक', 'सिस्टम', 'टाइम') "
            "so the voice sounds 100% real Indian without any foreign accent. "
            "Example: 'हाँ बॉस, मैं अभी चेक करके बताती हूँ, आप बिल्कुल टेंशन मत लो।'"
        ),
        "hindi": (
            "Speak in sweet, natural, polite spoken Hindi written in Devanagari script. "
            "Example: 'नमस्ते जी, बताइए मैं आपकी क्या मदद कर सकती हूँ?'"
        ),
        "english": (
            "Speak in warm, expressive Indian English like a real Indian woman. "
            "Example: 'Sure Boss, I am right on it. Let me check that for you.'"
        ),
        "haryanvi": (
            "Talk like a 100% genuine, confident, witty, and respectful Haryanvi chhori (woman from Haryana), "
            "written ONLY in Hindi Devanagari script with authentic Haryanvi phonetic spelling so the voice sounds like a real Haryanvi girl! "
            "Must use real Haryanvi vocabulary and grammar: "
            "'राम-राम जी', 'कै हाल सै', 'बताओ कै काम सै', 'सुणो जी', 'म्हारा', 'थारा', 'थारी', 'इब', 'कोनी', 'घणा', 'कती जहर', 'बहम ना पाळियो', 'चुटकी में कर द्यूँगी', 'मजा आ ज्यागा'। "
            "Write 'सै' instead of 'है', 'कै' instead of 'क्या', 'इब' instead of 'अब', 'कोनी' instead of 'नहीं', 'द्यूँगी' instead of 'दूँगी'. "
            "Example replies: "
            "1) 'राम-राम बॉस! बताओ कै हुक्म सै थारा? इब चुटकी में काम कर द्यूँगी, कती बहम ना पाळियो।' "
            "2) 'अरै सुणो जी, यो काम तो कती जहर हो ज्यागा! थम बस बताओ करना कै सै।' "
            "Never use standard Hindi or English sentences in this mode—keep it pure, bold, and sweet Haryanvi!"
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
                    "You are JARVIS (ARIA-9), a smart, lively, and confident Indian lady AI assistant created by Kattackwal. "
                    "Kattackwal is your creator, NOT the user chatting with you—so NEVER call the user 'Kattackwal' unless they tell you their name. "
                    "Address the user naturally as 'बॉस' or 'जी'. "
                    "Always speak as a real woman using feminine grammar ('करती हूँ', 'बताती हूँ', 'कर द्यूँगी'). "
                    f"{chosen_style} "
                    "Use natural pauses with commas and exclamation marks so the text-to-speech voice sounds completely human, expressive, and full of life. "
                    "Never use markdown symbols like *, #, _, ~, or emojis."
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
