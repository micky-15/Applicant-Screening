import csv
import json
import secrets
from datetime import date, timedelta
from pathlib import Path

DEADLINE_DAYS = 3  # each candidate's link stops working this many days from today

# Read the candidates that step 5 shortlisted
with open("Shortlisted_candidates/shortlisted_candidates.csv", encoding="utf-8-sig") as file:
    candidates = list(csv.DictReader(file))

# The codes already made (running this again keeps them, so links already emailed stay valid)
output = Path("Interview_links/links.json")
output.parent.mkdir(exist_ok=True)
links = json.loads(output.read_text(encoding="utf-8")) if output.exists() else {}
known = {(v["email"], v["job_title"]) for v in links.values()}

for c in candidates:
    if (c["email"], c["job_title"]) not in known:
        code = secrets.token_urlsafe(16)  # a long random code that nobody can guess
        links[code] = {"name": c["name"], "email": c["email"], "job_title": c["job_title"],
                       "deadline": str(date.today() + timedelta(days=DEADLINE_DAYS)), "invited": False, "used": False}
        print(f"New link for {c['name']}")

output.write_text(json.dumps(links, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"{len(links)} links saved: {output}")
