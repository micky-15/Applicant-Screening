import json
import os
import smtplib
from datetime import date
from email.message import EmailMessage
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # reads GMAIL_ADDRESS, GMAIL_APP_PASSWORD and INTERVIEW_URL from .env
sender, password, link = os.environ["GMAIL_ADDRESS"], os.environ["GMAIL_APP_PASSWORD"], os.environ["INTERVIEW_URL"]

EMAIL = """Dear {name},

Thank you for applying for the {job} position. We liked your application and would like to invite you to a short virtual interview.

WHAT TO EXPECT
- An AI interviewer will ask you a few questions. You speak your answers out loud.
- It takes about 10 minutes. You can start any time you are ready, but please finish by {deadline}.
- The interview is recorded (your video and the voices) and a written transcript is saved. These are only used to review your application.

BEFORE YOU START
- Use a computer with a camera and a microphone, and the Chrome or Edge browser.
- Sit in a quiet place with good light, and use headphones if you can.
- Make sure your internet connection is stable.

HOW TO START
1. Open this link: {link}
2. Type your personal interview code in the box: {code}
   The code works only once and only for you, so please do not share it.
3. Click "Start interview".
4. When the browser asks for permission to use your camera and microphone, click "Allow". The interview cannot start without both. If you clicked "Block" by mistake, click the camera icon in the address bar, allow both, and reload the page.
5. Wait a few seconds. The interviewer will greet you and ask the first question.
6. When the interviewer says the interview is finished, click "End interview". Please wait until the page says "Interview finished" before you close it.

If you have any problem, just reply to this email.

Kind regards,
The Hiring Team
"""

# Read the personal links that step 6a made, and keep only the candidates who have not been invited yet
file = Path("Interview_links/links.json")
links = json.loads(file.read_text(encoding="utf-8"))

with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
    server.login(sender, password)
    for code, c in links.items():
        if c["invited"]:
            print(f"Skipped {c['name']}: already invited (to send again, set \"invited\" to false in links.json)")
            continue
        mail = EmailMessage()
        mail["From"], mail["To"], mail["Subject"] = sender, c["email"], f"Invitation: virtual interview for {c['job_title']}"
        deadline = f"{date.fromisoformat(c['deadline']):%d %B %Y}"
        mail.set_content(EMAIL.format(name=c["name"], job=c["job_title"], link=link, code=code, deadline=deadline))
        server.send_message(mail)
        c["invited"] = True  # saved straight away, so running this again never emails the same person twice
        file.write_text(json.dumps(links, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Sent to {c['name']} <{c['email']}>")
