import json
import os
import smtplib
import threading
from datetime import date, datetime
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from dotenv import load_dotenv
from livekit import api

load_dotenv()  # reads LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, GMAIL_ADDRESS, GMAIL_APP_PASSWORD and HR_EMAIL from .env
GMAIL, GMAIL_PASSWORD, HR = os.environ["GMAIL_ADDRESS"], os.environ["GMAIL_APP_PASSWORD"], os.environ["HR_EMAIL"]
PAGE = Path(__file__).with_name("candidate_page.html")
RECORDINGS = Path("Interview_recordings")
RECORDINGS.mkdir(exist_ok=True)
LINKS = Path("Interview_links/links.json")  # the personal codes made by step 6a
lock = threading.Lock()  # so two candidates never change the links file at the same moment

THANKS = """Dear {name},

Thank you for taking part in the virtual interview for the {job} position. We have received your interview.

You will get feedback very soon.

Kind regards,
The Hiring Team
"""

NOTICE = """{name} <{email}> has taken the virtual interview for the {job} position.

Finished at: {time}
Video: {video}
Transcript file: {transcript_file}

TRANSCRIPT
{transcript}
"""


def load():
    return json.loads(LINKS.read_text(encoding="utf-8"))


def save(links):
    LINKS.write_text(json.dumps(links, indent=2, ensure_ascii=False), encoding="utf-8")


def send(to, subject, text):
    mail = EmailMessage()
    mail["From"], mail["To"], mail["Subject"] = GMAIL, to, subject
    mail.set_content(text)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL, GMAIL_PASSWORD)
        server.send_message(mail)


def notify(c):
    # The AI interviewer saved the transcript with the same room name in its file name
    transcript_file = next(Path("Interview_transcripts").glob(f"*_{c['room']}.json"), None)
    if transcript_file:
        turns = json.loads(transcript_file.read_text(encoding="utf-8"))
        transcript = "\n".join(f"{'Interviewer' if t['speaker'] == 'interviewer' else 'Candidate'}: {t['text']}" for t in turns)
    else:
        transcript = "(No transcript was found. The AI interviewer may not have been running.)"
    send(c["email"], "Thank you for taking part in the interview", THANKS.format(name=c["name"], job=c["job_title"]))
    send(HR, f"Interview completed: {c['name']} ({c['job_title']})", NOTICE.format(
        name=c["name"], email=c["email"], job=c["job_title"], time=f"{datetime.now():%d %B %Y, %H:%M}",
        video=(RECORDINGS / f"{c['room']}.webm").resolve(), transcript_file=transcript_file or "none", transcript=transcript))


class Handler(BaseHTTPRequestHandler):
    def reply(self, body: bytes, kind: str, status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/token":
            return self.reply(PAGE.read_bytes(), "text/html; charset=utf-8")
        with lock:
            links = load()
            c = links.get(self.headers.get("X-Code", ""))  # the candidate's personal code
            if not c or c["used"] or date.fromisoformat(c["deadline"]) < date.today():
                return self.reply(b'{"error": "This code is not valid, has expired, or was already used."}', "application/json", 403)
            # A new room for this candidate, and the code can never start a second interview
            c["used"], c["room"] = True, f"interview-{datetime.now():%Y-%m-%d_%H-%M-%S}"
            save(links)
        # A pass that only lets the candidate into that room
        grants = api.VideoGrants(room_join=True, room=c["room"])
        token = api.AccessToken().with_identity("candidate").with_grants(grants).to_jwt()
        self.reply(json.dumps({"url": os.environ["LIVEKIT_URL"], "token": token, "room": c["room"]}).encode(), "application/json")

    def do_POST(self):
        url = urlparse(self.path)
        room = parse_qs(url.query).get("room", [""])[0]
        code = self.headers.get("X-Code", "")
        with lock:
            links = load()
            c = links.get(code)
            if not c or c.get("room") != room:  # only the candidate who was given this room may use it
                return self.reply(b"not allowed", "text/plain", 403)
            if url.path == "/finish":  # the candidate pressed "End interview": send the two emails (once)
                if not c.get("finished"):
                    notify(c)
                    c["finished"] = True
                    save(links)
                return self.reply(b"ok", "text/plain")
        # The page sends the recording in small pieces; each piece is added to the end of the room's video file
        with open(RECORDINGS / f"{room}.webm", "ab") as file:
            file.write(self.rfile.read(int(self.headers["Content-Length"])))
        self.reply(b"ok", "text/plain")


print("Open http://localhost:8000 in Chrome or Edge (stop with Ctrl+C)")
ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
