
from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
from brain.offline_brain import get_reply

app = Flask(__name__)
CORS(app)

HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>JARVIS by Kattackwal</title>

<style>
* { box-sizing:border-box; }

body {
    margin:0;
    background:#030916;
    color:#e9faff;
    font-family:Arial,sans-serif;
    min-height:100vh;
}

header {
    padding:18px 25px;
    border-bottom:1px solid #123e5a;
    display:flex;
    justify-content:space-between;
    align-items:center;
    background:#071526;
}

.logo {
    color:#00eaff;
    font-size:23px;
    font-weight:bold;
    letter-spacing:3px;
}

.status {
    color:#39ff9b;
    font-size:12px;
}

.container {
    max-width:1150px;
    margin:auto;
    padding:25px;
}

.dashboard {
    display:grid;
    grid-template-columns:1fr 1fr;
    gap:22px;
}

.panel {
    background:linear-gradient(145deg,#0a2037,#07111f);
    border:1px solid #145276;
    border-radius:20px;
    padding:22px;
    box-shadow:0 0 25px #00c8ff0c;
}

h2 {
    color:#00eaff;
    font-size:17px;
    letter-spacing:2px;
}

/* FEMALE AI AVATAR */

.avatar-area {
    min-height:390px;
    display:flex;
    flex-direction:column;
    align-items:center;
    justify-content:center;
    overflow:hidden;
    position:relative;
    background:radial-gradient(circle,#123e63 0%,#071526 60%);
    border-radius:16px;
}

.orbit {
    position:absolute;
    width:270px;
    height:270px;
    border:1px solid #00dfff55;
    border-radius:50%;
    animation:rotate 12s linear infinite;
}

.orbit.two {
    width:315px;
    height:315px;
    border-style:dashed;
    animation-direction:reverse;
}

@keyframes rotate {
    to { transform:rotate(360deg); }
}

.avatar {
    position:relative;
    width:190px;
    height:245px;
    z-index:2;
    animation:float 3s ease-in-out infinite;
}

@keyframes float {
    50% { transform:translateY(-8px); }
}

/* Hair and face */

.hair {
    position:absolute;
    top:7px;
    left:20px;
    width:150px;
    height:190px;
    background:linear-gradient(90deg,#160d17,#49302c,#170d16);
    border-radius:75px 75px 48px 48px;
}

.face {
    position:absolute;
    top:31px;
    left:38px;
    width:115px;
    height:145px;
    background:linear-gradient(135deg,#e8b18d,#c98465);
    border-radius:48% 48% 45% 45%;
    overflow:hidden;
}

.fringe {
    position:absolute;
    top:15px;
    left:28px;
    width:125px;
    height:53px;
    background:#21131a;
    border-radius:70% 70% 35% 35%;
    z-index:3;
}

.eye {
    position:absolute;
    top:70px;
    width:10px;
    height:6px;
    background:#21151b;
    border-radius:50%;
}

.eye.left { left:25px; }
.eye.right { right:25px; }

.nose {
    position:absolute;
    left:55px;
    top:80px;
    width:5px;
    height:17px;
    border-right:2px solid #ad6b58;
    border-radius:50%;
}

.bindi {
    position:absolute;
    left:55px;
    top:59px;
    width:5px;
    height:5px;
    background:#b91e42;
    border-radius:50%;
}

.mouth {
    position:absolute;
    top:108px;
    left:47px;
    width:22px;
    height:5px;
    background:#8d2941;
    border-radius:50%;
    transition:height .08s;
}

.speaking .mouth {
    animation:talk .18s infinite alternate;
}

@keyframes talk {
    from { height:4px; }
    to { height:15px; }
}

.earring {
    position:absolute;
    top:110px;
    width:8px;
    height:15px;
    border:2px solid #ffd56a;
    border-radius:50%;
}

.earring.left { left:31px; }
.earring.right { right:31px; }

.neck {
    position:absolute;
    top:165px;
    left:80px;
    width:35px;
    height:35px;
    background:#bd8068;
}

.body {
    position:absolute;
    bottom:-10px;
    left:15px;
    width:160px;
    height:85px;
    background:linear-gradient(120deg,#073d68,#00b8c9);
    border:2px solid #00eaff;
    border-radius:70px 70px 15px 15px;
}

.avatar-label {
    z-index:3;
    margin-top:15px;
    color:#00eaff;
    font-weight:bold;
    letter-spacing:3px;
    font-size:14px;
}

.avatar-state {
    z-index:3;
    margin-top:8px;
    font-size:12px;
    color:#8baabd;
}

/* CHAT */

.chatbox {
    height:310px;
    overflow-y:auto;
    padding:10px;
    display:flex;
    flex-direction:column;
    gap:12px;
}

.message {
    padding:12px 15px;
    border-radius:13px;
    max-width:90%;
    font-size:14px;
    line-height:1.6;
    white-space:pre-wrap;
}

.user {
    align-self:flex-end;
    background:#075477;
}

.bot {
    align-self:flex-start;
    background:#102b40;
    border:1px solid #126184;
}

.controls {
    display:flex;
    gap:8px;
    margin-top:15px;
}

input {
    flex:1;
    min-width:0;
    background:#061321;
    border:1px solid #08799c;
    color:white;
    border-radius:10px;
    padding:14px;
    outline:none;
}

button {
    background:#00bcd4;
    border:0;
    padding:12px 16px;
    border-radius:10px;
    font-weight:bold;
    color:#001522;
    cursor:pointer;
}

button:hover {
    background:#65edff;
}

.voice-btn {
    background:#163b56;
    color:#00eaff;
    border:1px solid #08799c;
}

.bottom {
    text-align:center;
    color:#52768d;
    font-size:11px;
    margin-top:25px;
}

@media(max-width:750px) {
    .dashboard {
        grid-template-columns:1fr;
    }

    .container { padding:12px; }

    .avatar-area { min-height:350px; }

    header { padding:15px; }

    .controls { flex-wrap:wrap; }

    input { flex-basis:100%; }
}
</style>
</head>

<body>

<header>
    <div class="logo">JARVIS AI</div>
    <div class="status">● SYSTEM ONLINE</div>
</header>

<div class="container">

<div class="dashboard">

<!-- FEMALE AVATAR PANEL -->

<section class="panel">
<h2>AI ASSISTANT</h2>

<div class="avatar-area">

    <div class="orbit"></div>
    <div class="orbit two"></div>

    <div class="avatar" id="avatar">

        <div class="hair"></div>
        <div class="face">
            <div class="fringe"></div>
            <div class="bindi"></div>
            <div class="eye left"></div>
            <div class="eye right"></div>
            <div class="nose"></div>
            <div class="mouth"></div>
        </div>

        <div class="earring left"></div>
        <div class="earring right"></div>
        <div class="neck"></div>
        <div class="body"></div>

    </div>

    <div class="avatar-label">JARVIS ASSISTANT</div>
    <div class="avatar-state" id="avatarState">
        READY TO ASSIST YOU
    </div>

</div>
</section>

<!-- CHAT PANEL -->

<section class="panel">
<h2>CONVERSATION</h2>

<div class="chatbox" id="chat">
    <div class="message bot">
        Hello! I am your JARVIS assistant.
        How can I help you today?
    </div>
</div>

<div class="controls">
    <input id="message"
           placeholder="Ask JARVIS anything..."
           autocomplete="off">

    <button onclick="sendMessage()">SEND</button>
    <button class="voice-btn" onclick="startMic()">🎤</button>
</div>

<div class="controls">
    <button class="voice-btn" onclick="toggleVoice()"
            id="voiceButton">VOICE ON</button>
    <button class="voice-btn" onclick="stopSpeaking()">
        STOP VOICE
    </button>
</div>

</section>
</div>

<div class="bottom">
    JARVIS BY KATTACKWAL | FEMALE AI INTERFACE
</div>

</div>

<script>
const chat = document.getElementById("chat");
const input = document.getElementById("message");
const avatar = document.getElementById("avatar");
const avatarState = document.getElementById("avatarState");

let voiceEnabled = true;
let recognition = null;

function addMessage(text, type) {
    const div = document.createElement("div");
    div.className = "message " + type;
    div.textContent = text;
    chat.appendChild(div);
    chat.scrollTop = chat.scrollHeight;
}

function setSpeaking(value) {
    avatar.classList.toggle("speaking", value);
    avatarState.textContent = value
        ? "SPEAKING..."
        : "READY TO ASSIST YOU";
}

function speak(text) {
    if (!voiceEnabled || !("speechSynthesis" in window)) {
        setSpeaking(false);
        return;
    }

    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    const voices = window.speechSynthesis.getVoices();

    const indianVoice = voices.find(v =>
        v.lang.toLowerCase().startsWith("hi-in")
    ) || voices.find(v =>
        v.lang.toLowerCase().startsWith("en-in")
    );

    if (indianVoice) {
        utterance.voice = indianVoice;
    }

    utterance.lang = indianVoice
        ? indianVoice.lang
        : "hi-IN";

    utterance.rate = 0.95;
    utterance.pitch = 1.15;
    utterance.volume = 1;

    utterance.onstart = () => setSpeaking(true);
    utterance.onend = () => setSpeaking(false);
    utterance.onerror = () => setSpeaking(false);

    window.speechSynthesis.speak(utterance);
}

async function sendMessage() {
    const message = input.value.trim();

    if (!message) return;

    addMessage(message, "user");
    input.value = "";

    avatarState.textContent = "THINKING...";

    try {
        const response = await fetch("/chat", {
            method:"POST",
            headers:{
                "Content-Type":"application/json"
            },
            body:JSON.stringify({message:message})
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Backend error");
        }

        const reply = data.reply || data.error ||
                      "I could not generate a response.";

        addMessage(reply, "bot");
        speak(reply);

        if (!voiceEnabled) setSpeaking(false);

    } catch(error) {
        addMessage(
            "Connection error: " + error.message,
            "bot"
        );
        setSpeaking(false);
    }
}

function toggleVoice() {
    voiceEnabled = !voiceEnabled;

    document.getElementById("voiceButton").textContent =
        voiceEnabled ? "VOICE ON" : "VOICE OFF";

    if (!voiceEnabled) {
        stopSpeaking();
    }
}

function stopSpeaking() {
    if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
    }
    setSpeaking(false);
}

input.addEventListener("keydown", function(e) {
    if (e.key === "Enter") sendMessage();
});

function startMic() {
    const SpeechRecognition =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
        alert("Voice input is not supported in this browser.");
        return;
    }

    recognition = new SpeechRecognition();
    recognition.lang = "hi-IN";
    recognition.interimResults = false;

    recognition.onresult = function(event) {
        input.value = event.results[0][0].transcript;
        sendMessage();
    };

    recognition.onerror = function() {
        avatarState.textContent = "MICROPHONE ERROR";
    };

    recognition.start();
}
</script>

</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/health")
def health():
    return jsonify({"status": "online"})

@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json(silent=True) or {}
        message = data.get("message", "").strip()

        if not message:
            return jsonify({"error": "Message is empty"}), 400

        reply = get_reply(message)

        return jsonify({"reply": str(reply)})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=False)
