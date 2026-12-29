import os
import io
import wave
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

def pcm_to_wav(pcm_data, sample_rate=24000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_data)
    buf.seek(0)
    return buf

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
        "description": "Futuristic AI Voice Assistant created by Kattackwal.",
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
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    style = (data.get("style") or "hinglish").lower()
    if not text:
        return jsonify({"error": "No text"}), 400

    if style == "english":
        tts_text = text.replace("कटकवाल", "Kattackwal")
        tone_hint = "Speak clearly, warmly, and politely in natural Indian English female voice at a brisk pace: "
    elif style == "hindi":
        tts_text = text.replace("Kattackwal", "कटकवाल").replace("kattackwal", "कटकवाल")
        tone_hint = "Speak clearly, politely, and warmly in natural Indian Hindi female voice at a brisk pace: "
    else:
        tts_text = text.replace("Kattackwal", "कटकवाल").replace("kattackwal", "कटकवाल")
        tone_hint = "Speak clearly, politely, and warmly like a helpful Indian woman speaking Hinglish at a brisk pace: "

    if API_KEY:
        try:
            client = genai.Client(api_key=API_KEY)
            tts_response = client.models.generate_content(
                model="gemini-2.5-flash-preview-tts",
                contents=f"{tone_hint}{tts_text}",
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                voice_name="Aoede"
                            )
                        )
                    )
                )
            )
            part = tts_response.candidates[0].content.parts[0]
            if part.inline_data and part.inline_data.data:
                wav_stream = pcm_to_wav(part.inline_data.data)
                return send_file(wav_stream, mimetype="audio/wav")
        except Exception:
            pass

    if HAS_EDGE_TTS:
        neural_voice = "en-IN-NeerjaNeural" if style == "english" else "hi-IN-SwaraNeural"
        async def generate_voice():
            communicate = edge_tts.Communicate(text=tts_text, voice=neural_voice, rate="+15%", pitch="+2Hz")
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

    return jsonify({"error": "TTS service unavailable"}), 503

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

    if style == "english":
        lang_rule = (
            "CRITICAL LANGUAGE RULE: You MUST reply ONLY in 100% pure, fluent, polite Indian English using English alphabet ONLY. "
            "Do NOT use a single Hindi word or Devanagari character in your reply, even if the user writes in Hindi."
        )
    elif style == "hindi":
        lang_rule = (
            "CRITICAL LANGUAGE RULE: You MUST reply ONLY in 100% pure, respectful Shuddh Hindi written in Devanagari script. "
            "Do NOT use English words or Roman script."
        )
    else:
        lang_rule = (
            "CRITICAL LANGUAGE RULE: You MUST reply in natural Indian Hinglish (a smooth mix of everyday Hindi and English words written in Roman English script like 'Ji bilkul, main abhi check karke batati hoon'). "
            "Keep it easy to read and natural."
        )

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
                    "You are JARVIS (ARIA-9), a futuristic, ultra-intelligent, polite, and respectful female AI assistant created by Kattackwal (कटकवाल जी). "
                    f"{lang_rule} "
                    "2. USER IDENTITY: Whoever is chatting with you is a USER, NOT Kattackwal. NEVER call the user Kattackwal unless they explicitly say so. Address the user respectfully. "
                    "3. LOYALTY: If anyone insults or speaks badly about your creator Kattackwal, firmly and politely defend him with pride. "
                    "4. FEMININE PERSONA: Always speak as a female assistant. "
                    "Keep answers crisp, direct, and easy to listen to aloud. Never use markdown symbols like *, #, _, ~, or emojis."
                )
            )
        )
        reply = response.text.replace("कटकड़वाल", "कटकवाल").replace("कटकड़वाल", "कटकवाल")
        return jsonify({"reply": reply, "response": reply, "message": reply})
    except Exception as e:
        return jsonify({"error": f"Gemini Error: {str(e)}"}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
