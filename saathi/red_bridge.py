#!/usr/bin/env python3
"""
RED Bridge v2 — Kunal ke Mac pe chalta hai, RED (browser) ke orders maanta hai.
~/RED/red_config.json:
{ "gmail_user": "...", "gmail_app_password": "xxxx xxxx xxxx xxxx", "token": "red123" }
Update ke baad START.command dobara chalao.
"""
import json, os, re, sys, subprocess, platform, webbrowser, smtplib, urllib.request, urllib.parse, threading, time, base64, asyncio, tempfile
from email.mime.text import MIMEText
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = 5050
HERE = os.path.dirname(os.path.abspath(__file__))
ME = os.path.abspath(__file__)
OS = platform.system()

def cfg():
    try: return json.load(open(os.path.join(HERE, "red_config.json"), encoding="utf-8"))
    except Exception: return {}

APP_ALIASES = {
    "chrome": {"Darwin": "Google Chrome", "Windows": "chrome", "Linux": "google-chrome"},
    "comet": {"Darwin": "Comet"},
    "safari": {"Darwin": "Safari"},
    "youtube": {"url": "https://www.youtube.com"},
    "youtube music": {"url": "https://music.youtube.com"},
    "spotify": {"Darwin": "Spotify", "Windows": "spotify", "Linux": "spotify"},
    "vs code": {"Darwin": "Visual Studio Code", "Windows": "code", "Linux": "code"},
    "vscode": {"Darwin": "Visual Studio Code", "Windows": "code", "Linux": "code"},
    "code": {"Darwin": "Visual Studio Code"},
    "notes": {"Darwin": "Notes"}, "notepad": {"Darwin": "TextEdit", "Windows": "notepad"},
    "calculator": {"Darwin": "Calculator", "Windows": "calc"},
    "terminal": {"Darwin": "Terminal", "Windows": "cmd"},
    "finder": {"Darwin": "Finder"}, "music": {"Darwin": "Music"}, "photos": {"Darwin": "Photos"},
    "slack": {"Darwin": "Slack"}, "discord": {"Darwin": "Discord"}, "zoom": {"Darwin": "zoom.us"},
    "whatsapp": {"url": "https://web.whatsapp.com"}, "gmail": {"url": "https://mail.google.com"},
    "linkedin": {"url": "https://www.linkedin.com"}, "github": {"url": "https://github.com"},
    "chatgpt": {"url": "https://chat.openai.com"}, "claude": {"url": "https://claude.ai"},
    "google": {"url": "https://www.google.com"},
}

def osa(script):
    r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=20)
    return (r.stdout or r.stderr).strip()

def open_app(name):
    key = (name or "").lower().strip(); a = APP_ALIASES.get(key)
    if a and "url" in a: webbrowser.open(a["url"]); return f"{name} khol diya"
    target = (a or {}).get(OS, name)
    try:
        if OS == "Darwin":
            r = subprocess.run(["open", "-a", target], capture_output=True, text=True)
            if r.returncode != 0: return f"'{name}' naam ka app nahi mila"
        elif OS == "Windows": subprocess.Popen(f'start "" "{target}"', shell=True)
        else: subprocess.Popen([target], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return f"{name} khol diya"
    except Exception as e: return f"{name} nahi khula: {e}"

def close_app(name):
    key = (name or "").lower().strip(); target = APP_ALIASES.get(key, {}).get(OS, name)
    try:
        if OS == "Darwin": osa(f'tell application "{target}" to quit')
        elif OS == "Windows": subprocess.run(["taskkill", "/IM", target + ".exe", "/F"], capture_output=True)
        else: subprocess.run(["pkill", "-f", target], capture_output=True)
        return f"{name} band kar diya"
    except Exception as e: return f"{name} band nahi hua: {e}"

def play_music(query):
    q = urllib.parse.quote_plus(query or "lofi hindi songs")
    try:
        req = urllib.request.Request("https://www.youtube.com/results?search_query=" + q, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=8).read().decode("utf-8", "ignore")
        m = re.search(r'"videoId":"([A-Za-z0-9_-]{11})"', html)
        if m: webbrowser.open("https://www.youtube.com/watch?v=" + m.group(1)); return f"'{query}' YouTube pe chala diya"
    except Exception: pass
    webbrowser.open("https://music.youtube.com/search?q=" + q); return f"'{query}' YouTube Music pe khol diya"

def media(key):
    key = (key or "pause").lower()
    if OS == "Darwin":
        if key in ("mute",): osa("set volume output muted true"); return "mute kar diya"
        if key in ("unmute",): osa("set volume output muted false"); return "unmute kar diya"
        if key in ("volume_up", "up"): osa("set volume output volume ((output volume of (get volume settings)) + 15)"); return "awaaz badha di"
        if key in ("volume_down", "down"): osa("set volume output volume ((output volume of (get volume settings)) - 15)"); return "awaaz kam kar di"
        m = re.match(r"volume_(\d+)", key)
        if m: osa(f"set volume output volume {min(100, int(m.group(1)))}"); return f"volume {m.group(1)} kar diya"
        # play/pause/next/prev via media keys (System Events)
        code = {"pause": 16, "play": 16, "next": 19, "prev": 20}.get(key)
        if code is not None:
            osa(f'tell application "System Events" to key code {code}')  # may need Accessibility permission
            # also try YouTube/Chrome tab JS as fallback
            return f"{key} bhej diya"
        return f"'{key}' samajh nahi aaya"
    try:
        import pyautogui
        pyautogui.press({"pause": "playpause", "play": "playpause", "next": "nexttrack", "prev": "prevtrack", "mute": "volumemute", "volume_up": "volumeup", "volume_down": "volumedown"}.get(key, key)); return f"{key} ho gaya"
    except ImportError: return "pyautogui nahi hai — pip install pyautogui"

def send_email(to, subject, body):
    c = cfg(); user = c.get("gmail_user"); pw = c.get("gmail_app_password")
    if not (user and pw): return "Gmail app password ~/RED/red_config.json mein nahi hai — mail nahi gayi"
    msg = MIMEText(body or "", "plain", "utf-8"); msg["Subject"] = subject or ""; msg["From"] = user; msg["To"] = to
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as s:
        s.login(user, pw.replace(" ", "")); s.sendmail(user, [to], msg.as_string())
    return f"Mail bhej di: {to} — {subject}"

def notify(text):
    if OS == "Darwin": osa(f'display notification "{(text or "").replace(chr(34), "")}" with title "RED"'); return "notification bhej di"
    return "notification sirf Mac pe"

def type_text(text):
    if OS == "Darwin":
        safe = (text or "").replace("\\", "\\\\").replace('"', '\\"')
        osa(f'tell application "System Events" to keystroke "{safe}"'); return "type kar diya"
    return "type sirf Mac pe"

def tts(text, voice):
    """Microsoft neural voice via edge-tts (free). Returns base64 mp3."""
    try:
        import edge_tts
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "--user", "-q", "edge-tts"], capture_output=True)
        import edge_tts
    voice = voice or "hi-IN-MadhurNeural"
    path = os.path.join(tempfile.gettempdir(), f"red_tts_{int(time.time()*1000)}.mp3")
    async def go():
        await edge_tts.Communicate(text, voice, rate="+5%").save(path)
    asyncio.run(go())
    data = open(path, "rb").read(); os.remove(path)
    return {"audio_b64": base64.b64encode(data).decode(), "mime": "audio/mpeg"}

def run(action, arg):
    a = arg or {}
    if action == "open_app":   return open_app(a.get("name"))
    if action == "close_app":  return close_app(a.get("name"))
    if action == "open_url":   webbrowser.open(a.get("url", "")); return "link khol diya"
    if action == "play_music": return play_music(a.get("query"))
    if action == "media":      return media(a.get("key"))
    if action == "send_email": return send_email(a.get("to", ""), a.get("subject", ""), a.get("body", ""))
    if action == "notify":     return notify(a.get("text"))
    if action == "search":     webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote_plus(a.get("query", ""))); return "Google pe search khol diya"
    if action == "type_text":  return type_text(a.get("text"))
    if action == "sleep":      osa('tell application "System Events" to sleep'); return "Mac sula diya"
    if action == "lock":       subprocess.run(["pmset", "displaysleepnow"]); return "screen lock kar di"
    if action == "screenshot": p = os.path.expanduser("~/Desktop/red_screenshot.png"); subprocess.run(["screencapture", "-x", p]); return f"screenshot liya: {p}"
    if action == "tts":        return tts(a.get("text", ""), a.get("voice"))
    if action == "say":        subprocess.Popen(["say", "-v", a.get("voice", "Lekha"), a.get("text", "")]); return "bol diya"
    return f"'{action}' samajh nahi aaya"

class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Red-Token")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Private-Network", "true")
    def do_OPTIONS(self): self.send_response(204); self._cors(); self.end_headers()
    def do_GET(self):
        self.send_response(200); self._cors(); self.send_header("Content-Type", "application/json"); self.end_headers()
        try:
            import edge_tts; has_tts = True
        except Exception: has_tts = False
        self.wfile.write(json.dumps({"ok": True, "v": 3, "os": OS, "mail": bool(cfg().get("gmail_app_password")), "tts": has_tts}).encode())
    def do_POST(self):
        if self.headers.get("X-Red-Token") != cfg().get("token", "red123"):
            self.send_response(403); self._cors(); self.end_headers(); return
        n = int(self.headers.get("Content-Length", 0)); data = json.loads(self.rfile.read(n) or b"{}")
        try: result = run(data.get("action"), data.get("arg"))
        except Exception as e: result = f"error: {e}"
        print(f"[RED] {data.get('action')} -> {str(result)[:80]}", flush=True)
        self.send_response(200); self._cors(); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps({"result": result}).encode())
    def log_message(self, *a): pass

if __name__ == "__main__":
    print(f"RED Bridge v2 → http://127.0.0.1:{PORT} (OS: {OS})", flush=True)
    HTTPServer(("127.0.0.1", PORT), H).serve_forever()
