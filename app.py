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
    return jsonify({"status": "online", "service": "JARVIS by Kattackwal"})

@app.get("/manifest.json")
def manifest():
    return jsonify({
        "id": "/",
        "name": "JARVIS by Kattackwal",
        "short_name": "JARVIS AI",
        "description": "Smart Indian AI Voice Assistant created by Kattackwal.",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#020611",
        "theme_color": "#00f3ff"
    })

@app.get("/sw.js")
def service_worker():
    return 'self.addEventListener("fetch", e => e.respondWith(fetch(e.request)));', 200, {"Content-Type": "application/javascript"}

@app.post("/speak")
def speak_audio():
    data = request.get_json(silent=True) or {}
    raw_text = (data.get("text") or "").strip()
    voice_choice = data.get("voice") or "hi-IN-AnanyaNeural"
    clean_text = re.sub(r'[^\w\s.,?!।\'-]', '', raw_text, flags=re.UNICODE).strip()

    if not clean_text:
        return jsonify({"error": "No text"}), 400

    # Map voice choices to ultra-fast, natural Indian female neural voices
    voice_map = {
        "Aoede": "hi-IN-AnanyaNeural",
        "Kore": "en-IN-NeerjaExpressiveNeural",
        "Zephyr": "en-IN-AnanyaNeural",
        "en-IN-NeerjaExpressiveNeural": "en-IN-NeerjaExpressiveNeural"
    }
    final_voice = voice_map.get(voice_choice, "hi-IN-AnanyaNeural")

    async def fast_voice():
        communicate = edge_tts.Communicate(clean_text, final_voice, rate="+6%", pitch="+2Hz")
        audio_bytes = io.BytesIO()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_bytes.write(chunk["data"])
        audio_bytes.seek(0)
        return audio_bytes

    try:
        audio_stream = asyncio.run(fast_voice())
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
        for item in history[-20:]:
            role = "User" if item.get("type") == "user" else "JARVIS"
            conversation += f"{role}: {item.get('text', '')}\n"

        full_prompt = f"{conversation}User: {message}\nJARVIS:" if conversation else message

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=full_prompt,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You are JARVIS, a super-intelligent, sweet, warm, and charming Indian female AI assistant created by Kattackwal. "
                    "Keep your answers crisp, natural, and conversational (2-3 sentences max unless asked for details) so voice replies feel instant. "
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
        return jsonify({"error": f"AI Error: {str(e)}"}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
