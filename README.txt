JARVIS BY KATTACKWAL - CLOUD STARTER

This starter serves your existing index.html from a Render web service.
The /health endpoint confirms the cloud server is running.
The /chat endpoint is intentionally a placeholder until an AI provider is selected
that permits the intended public audience. Do not add the Gemini key to this starter.

Render settings (if creating the service manually):
Build command: pip install -r requirements.txt
Start command: gunicorn app:app --bind 0.0.0.0:$PORT
Health check path: /health

Render free web services may sleep after inactivity, so this is not guaranteed
continuous always-on compute. The website is hosted in the cloud and does not
require your laptop to stay on.
