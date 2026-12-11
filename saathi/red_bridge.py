#!/usr/bin/env python3
"""
RED Bridge — Kunal ke laptop pe chalta hai, RED (browser) ke orders maanta hai.
Chalao:  python red_bridge.py
Phir RED page kholo — "bridge: online" dikhega.

Config (same folder mein red_config.json, optional):
{
  "gmail_user": "kunalkishor225@gmail.com",
  "gmail_app_password": "xxxx xxxx xxxx xxxx",   # Google > Security > App passwords
  "token": "red123"                             # RED page mein yahi token daalo
}
"""
import json, os, re, sys, subprocess, platform, webbrowser, smtplib, urllib.request, urllib.parse
from email.mime.text import MIMEText
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = 5050
HERE = os.path.dirname(os.path.abspath(__file__))
CFG = {}
try:
    CFG = json.load(open(os.path.join(HERE, "red_config.json"), encoding="utf-8"))
except Exception:
    pass
TOKEN = CFG.get("token", "red123")
OS = platform.system()  # Windows / Darwin / Linux

APP_ALIASES = {
    "chrome": {"Windows": "chrome", "Darwin": "Google Chrome", "Linux": "google-chrome"},
    "youtube": {"url": "https://www.youtube.com"},
    "youtube music": {"url": "https://music.youtube.com"},
    "spotify": {"Windows": "spotify", "Darwin": "Spotify", "Linux": "spotify"},
    "vs code": {"Windows": "code", "Darwin": "Visual Studio Code", "Linux": "code"},
    "vscode": {"Windows": "code", "Darwin": "Visual Studio Code", "Linux": "code"},
    "notepad": {"Windows": "notepad", "Darwin": "TextEdit", "Linux": "gedit"},
    "calculator": {"Windows": "calc", "Darwin": "Calculator", "Linux": "gnome-calculator"},
    "terminal": {"Windows": "cmd", "Darwin": "Terminal", "Linux": "gnome-terminal"},
    "whatsapp": {"url": "https://web.whatsapp.com"},
    "gmail": {"url": "https://mail.google.com"},
    "linkedin": {"url": "https://www.linkedin.com"},
    "github": {"url": "https://github.com"},
    "chatgpt": {"url": "https://chat.openai.com"},
    "claude": {"url": "https://claude.ai"},
}

def open_app(name):
    key = name.lower().strip()
    a = APP_ALIASES.get(key)
    if a and "url" in a:
        webbrowser.open(a["url"]); return f"{name} khol diya"
    target = (a or {}).get(OS, name)
    try:
        if OS == "Windows":
            subprocess.Popen(f'start "" "{target}"', shell=True)
        elif OS == "Darwin":
            subprocess.Popen(["open", "-a", target])
        else:
            subprocess.Popen([target], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return f"{name} khol diya"
    except Exception as e:
        return f"{name} nahi khula: {e}"

def close_app(name):
    key = name.lower().strip()
    a = APP_ALIASES.get(key, {})
    target = a.get(OS, name)
    try:
        if OS == "Windows":
            exe = target if target.endswith(".exe") else target + ".exe"
            subprocess.run(["taskkill", "/IM", exe, "/F"], capture_output=True)
        elif OS == "Darwin":
            subprocess.run(["osascript", "-e", f'quit app "{target}"'], capture_output=True)
        else:
            subprocess.run(["pkill", "-f", target], capture_output=True)
        return f"{name} band kar diya"
    except Exception as e:
        return f"{name} band nahi hua: {e}"

def play_music(query):
    q = urllib.parse.quote_plus(query)
    try:
        req = urllib.request.Request("https://www.youtube.com/results?search_query=" + q,
                                     headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=8).read().decode("utf-8", "ignore")
        m = re.search(r'"videoId":"([A-Za-z0-9_-]{11})"', html)
        if m:
            webbrowser.open("https://www.youtube.com/watch?v=" + m.group(1))
            return f"'{query}' YouTube pe chala diya"
    except Exception:
        pass
    webbrowser.open("https://music.youtube.com/search?q=" + q)
    return f"'{query}' YouTube Music pe khol diya"

def media_key(key):
    try:
        import pyautogui
    except ImportError:
        return "pyautogui nahi hai — 'pip install pyautogui' chalao"
    k = {"pause": "playpause", "play": "playpause", "next": "nexttrack", "prev": "prevtrack",
         "mute": "volumemute", "volume_up": "volumeup", "volume_down": "volumedown"}.get(key, key)
    pyautogui.press(k); return f"{key} ho gaya"

def send_email(to, subject, body):
    user = CFG.get("gmail_user"); pw = CFG.get("gmail_app_password")
    if not (user and pw):
        return "Gmail app password red_config.json mein nahi hai — mail nahi bheja"
    msg = MIMEText(body, "plain", "utf-8"); msg["Subject"] = subject; msg["From"] = user; msg["To"] = to
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as s:
        s.login(user, pw.replace(" ", "")); s.sendmail(user, [to], msg.as_string())
    return f"Mail bhej diya: {to} — {subject}"

def notify(text):
    try:
        if OS == "Darwin":
            subprocess.run(["osascript", "-e", f'display notification "{text}" with title "RED"'])
        elif OS == "Windows":
            subprocess.run(["powershell", "-c", f"[void][System.Reflection.Assembly]::LoadWithPartialName('System.Windows.Forms');$n=New-Object System.Windows.Forms.NotifyIcon;$n.Icon=[System.Drawing.SystemIcons]::Information;$n.Visible=$true;$n.ShowBalloonTip(5000,'RED','{text}',[System.Windows.Forms.ToolTipIcon]::Info)"], capture_output=True)
        else:
            subprocess.run(["notify-send", "RED", text])
        return "notification bhej di"
    except Exception as e:
        return f"notification fail: {e}"

def run(action, arg):
    arg = arg or {}
    if action == "open_app":    return open_app(arg.get("name", ""))
    if action == "close_app":   return close_app(arg.get("name", ""))
    if action == "open_url":    webbrowser.open(arg.get("url", "")); return "link khol diya"
    if action == "play_music":  return play_music(arg.get("query", ""))
    if action == "media":       return media_key(arg.get("key", "pause"))
    if action == "send_email":  return send_email(arg.get("to", ""), arg.get("subject", ""), arg.get("body", ""))
    if action == "notify":      return notify(arg.get("text", ""))
    if action == "search":      webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote_plus(arg.get("query", ""))); return "Google pe search khol diya"
    return f"'{action}' samajh nahi aaya"

class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Red-Token")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Private-Network", "true")
    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()
    def do_GET(self):
        self.send_response(200); self._cors(); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps({"ok": True, "os": OS, "mail": bool(CFG.get("gmail_app_password"))}).encode())
    def do_POST(self):
        if self.headers.get("X-Red-Token") != TOKEN:
            self.send_response(403); self._cors(); self.end_headers(); return
        n = int(self.headers.get("Content-Length", 0)); data = json.loads(self.rfile.read(n) or b"{}")
        try:
            result = run(data.get("action"), data.get("arg"))
        except Exception as e:
            result = f"error: {e}"
        print(f"[RED] {data.get('action')} {data.get('arg')} -> {result}")
        self.send_response(200); self._cors(); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps({"result": result}).encode())
    def log_message(self, *a): pass

if __name__ == "__main__":
    print(f"RED Bridge chal raha hai  →  http://localhost:{PORT}   (OS: {OS}, token: {TOKEN})")
    print("Mail:", "ready" if CFG.get("gmail_app_password") else "red_config.json mein gmail_app_password daalo")
    HTTPServer(("127.0.0.1", PORT), H).serve_forever()
