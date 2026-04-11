#!/usr/bin/env python3
"""AURA Web UI — Optional lightweight HTTP chat interface.

Runs a local web server so AURA can be accessed from a browser on the LAN.
Built with only the Python standard library (no Flask/Django needed).

Usage:
    python -m interface.web              # http://localhost:8080
    python -m interface.web --port 9090  # custom port
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler

from aura.chat import (
    _build_prompt,
    _get_llm,
    generate_response,
    load_history,
    save_turn,
)

# Will be set in main()
_llm = None

HTML_PAGE = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AURA</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { font-family: 'Segoe UI', system-ui, sans-serif; background: #0a0a0a; color: #e0e0e0; }
  #app { max-width: 800px; margin: 0 auto; padding: 20px; display: flex; flex-direction: column; height: 100vh; }
  h1 { text-align: center; color: #00bcd4; margin-bottom: 4px; font-size: 1.8em; }
  .subtitle { text-align: center; color: #666; margin-bottom: 20px; font-size: 0.9em; }
  #chat { flex: 1; overflow-y: auto; padding: 10px; border: 1px solid #222; border-radius: 8px; background: #111; }
  .msg { margin: 10px 0; padding: 10px 14px; border-radius: 12px; max-width: 80%; line-height: 1.5; }
  .user { background: #1a3a2a; margin-left: auto; text-align: right; }
  .aura { background: #1a2a3a; }
  .role { font-size: 0.75em; color: #888; margin-bottom: 2px; }
  #input-row { display: flex; gap: 8px; margin-top: 12px; }
  #msg { flex: 1; padding: 12px; border: 1px solid #333; border-radius: 8px; background: #181818; color: #e0e0e0; font-size: 1em; }
  #msg:focus { outline: none; border-color: #00bcd4; }
  #send { padding: 12px 24px; border: none; border-radius: 8px; background: #00bcd4; color: #000; font-weight: bold; cursor: pointer; }
  #send:hover { background: #00e5ff; }
</style>
</head>
<body>
<div id="app">
  <h1>A U R A</h1>
  <p class="subtitle">Autonomous Universal Reasoning Architecture</p>
  <div id="chat"></div>
  <div id="input-row">
    <input id="msg" placeholder="Talk to AURA …" autocomplete="off">
    <button id="send">Send</button>
  </div>
</div>
<script>
const chat = document.getElementById('chat');
const msgInput = document.getElementById('msg');
const sendBtn = document.getElementById('send');

function addMsg(role, text) {
  const d = document.createElement('div');
  d.className = 'msg ' + (role === 'user' ? 'user' : 'aura');
  const r = document.createElement('div');
  r.className = 'role';
  r.textContent = role === 'user' ? 'You' : 'AURA';
  d.appendChild(r);
  d.appendChild(document.createTextNode(text));
  chat.appendChild(d);
  chat.scrollTop = chat.scrollHeight;
}

async function send() {
  const text = msgInput.value.trim();
  if (!text) return;
  msgInput.value = '';
  addMsg('user', text);
  sendBtn.disabled = true;
  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({message: text}),
    });
    const data = await res.json();
    addMsg('aura', data.reply || '(no response)');
  } catch (e) {
    addMsg('aura', '[error] ' + e.message);
  }
  sendBtn.disabled = false;
  msgInput.focus();
}

sendBtn.addEventListener('click', send);
msgInput.addEventListener('keydown', e => { if (e.key === 'Enter') send(); });
msgInput.focus();

// Load history
fetch('/api/history').then(r => r.json()).then(data => {
  (data.history || []).forEach(t => addMsg(t.role, t.content));
});
</script>
</body>
</html>
"""


class AuraHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the AURA web UI."""

    def log_message(self, format, *args):  # noqa: A002
        # Quieter logging
        pass

    def do_GET(self):  # noqa: N802
        if self.path == "/" or self.path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode())
        elif self.path == "/api/history":
            history = load_history()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"history": history}).encode())
        else:
            self.send_error(404)

    def do_POST(self):  # noqa: N802
        if self.path == "/api/chat":
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length))
            user_msg = body.get("message", "").strip()
            if not user_msg:
                self.send_error(400, "Empty message")
                return

            save_turn("user", user_msg)
            history = load_history()
            messages = _build_prompt(history, user_msg)

            global _llm
            reply = generate_response(_llm, messages)
            save_turn("assistant", reply)

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"reply": reply}).encode())
        else:
            self.send_error(404)


def main() -> None:
    parser = argparse.ArgumentParser(description="AURA web UI")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--host", default="0.0.0.0")
    args = parser.parse_args()

    global _llm
    _llm = _get_llm()

    server = HTTPServer((args.host, args.port), AuraHandler)
    print(f"[AURA/Web] Listening on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[AURA/Web] Shutting down.")
        server.shutdown()


if __name__ == "__main__":
    main()
