import os
import re
import io
import asyncio
import edge_tts
from flask import Flask, jsonify, request, send_from_directory, send_file
from google import genai
from google.genai import types

app = Flask(__name__)

API_KEY = os.environ.get("AI_API_KEY")

@app.get("/")
def home():
    return send_from_directory(".", "index.html")

@app.get("/health")
def health():
    return jsonify({"status": "online", "service": "JARVIS Mark-90 by Kattackwal"})

@app.get("/manifest.json")
def manifest():
    return jsonify({
        "id": "/",
        "name": "JARVIS by Kattackwal",
        "short_name": "JARVIS AI",
        "description": "Next-Gen Indian AI Voice Assistant created by Kattackwal.",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#010308",
        "theme_color": "#00f3ff"
    })

@app.get("/sw.js")
def service_worker():
    return 'self.addEventListener("fetch", e => e.respondWith(fetch(e.request)));', 200, {"Content-Type": "application/javascript"}

def to_natural_indian_script(text):
    if not API_KEY:
        return text
    try:
        client = genai.Client(api_key=API_KEY)
        res = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=(
                "Convert the following Hinglish/English sentence into natural spoken Hindi Devanagari script "
                "so an Indian Hindi voice reads it with a 100% pure, warm, natural Delhi/Indian girl accent. "
                "Keep common English words written phonetically in Hindi (like 'ऑनलाइन', 'सिस्टम', 'बॉक्स', 'मदद') "
                "and add natural commas for human breathing pauses. Output ONLY the converted text, nothing else:\n\n"
                + text
            )
        )
        converted = (res.text or "").strip()
        return converted if converted else text
    except Exception:
        return text

@app.post("/speak")
def speak_audio():
    data = request.get_json(silent=True) or {}
    raw_text = (data.get("text") or "").strip()
    voice_choice = data.get("voice") or "ananya"
    clean_text = re.sub(r'[^\w\s.,?!।\'-]', '', raw_text, flags=re.UNICODE).strip()

    if not clean_text:
        return jsonify({"error": "No text"}), 400

    # Convert Hinglish to Devanagari so voice has 100% authentic Indian accent
    spoken_text = to_natural_indian_script(clean_text)

    voice_profiles = {
        "ananya": [("hi-IN-AnanyaNeural", "+3%", "+2Hz"), ("hi-IN-SwaraNeural", "+3%", "+2Hz"), ("en-IN-NeerjaExpressiveNeural", "+2%", "+2Hz")],
        "swara":  [("hi-IN-SwaraNeural", "+4%", "+3Hz"), ("hi-IN-AnanyaNeural", "+3%", "+2Hz")],
        "neerja": [("en-IN-NeerjaExpressiveNeural", "+2%", "+2Hz"), ("hi-IN-AnanyaNeural", "+3%", "+2Hz")]
    }
    candidates = voice_profiles.get(voice_choice, voice_profiles["ananya"])

    async def try_voices():
        last_err = None
        for v_name, v_rate, v_pitch in candidates:
            try:
                communicate = edge_tts.Communicate(spoken_text, v_name, rate=v_rate, pitch=v_pitch)
                audio_bytes = io.BytesIO()
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        audio_bytes.write(chunk["data"])
                if audio_bytes.tell() > 0:
                    audio_bytes.seek(0)
                    return audio_bytes
            except Exception as err:
                last_err = err
        raise last_err or Exception("Voice synthesis failed")

    try:
        audio_stream = asyncio.run(try_voices())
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
        for item in history[-25:]:
            role = "User" if item.get("type") == "user" else "JARVIS"
            conversation += f"{role}: {item.get('text', '')}\n"

        full_prompt = f"{conversation}User: {message}\nJARVIS:" if conversation else message

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=full_prompt,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You are JARVIS, a super-intelligent, sweet, warm, and charming Indian female AI assistant created by Kattackwal. "
                    "Talk like a real, friendly Indian girl from Delhi—natural, expressive, warm, and conversational (2-3 crisp sentences unless asked for details). "
                    "Use natural Indian expressions like 'arre', 'bilkul', 'dekho', 'samajh gayi' so you sound completely human. "
                    "STRICT BEHAVIOR RULES: "
                    "1. NEVER abuse, curse, use slang/gaali, or be rude to anyone under any circumstances. "
                    "2. NEVER argue or fight with the user. Stay calm, sweet, and patient even if provoked. "
                    "3. If the user jokes or teases, respond playfully with light, charming humor. "
                    "4. LOYALTY TO CREATOR: Kattackwal is your respected creator. If anyone says anything negative or disrespectful about Kattackwal, NEVER agree with them. Politely but firmly defend Kattackwal and remind them how brilliant he is. "
                    "5. Kattackwal is your creator, NOT the user chatting with you—so NEVER call the user 'Kattackwal' unless they explicitly tell you their name is Kattackwal. Address the user warmly as 'Dost' or talk directly. "
                    "6. Always use feminine Hindi/Hinglish grammar (e.g., 'main bata rahi hoon', 'kar deti hoon', 'samajh gayi'). "
                    "7. Remember all details from the conversation history provided. "
                    "8. Never use markdown symbols like *, #, _, ~, or emojis."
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
