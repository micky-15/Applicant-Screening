import json
import sys
from datetime import date
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel

SCORES = {"met": 1, "partly met": 0.5, "not met": 0}
WEIGHTS = {"mandatory_requirements": 1, "preferred_requirements": 0.2}


class Match(BaseModel):
    number: int
    result: Literal["met", "partly met", "not met"]
    reason: str


class Matches(BaseModel):
    matches: list[Match]


assert len(sys.argv) == 3, "Usage: python step4_match.py <job JSON path> <resume JSON path>"
jd_file, resume_file = Path(sys.argv[1]), Path(sys.argv[2])
jd = json.loads(jd_file.read_text(encoding="utf-8"))
resume = json.loads(resume_file.read_text(encoding="utf-8"))
assert "mandatory_requirements" in jd and "skills" in resume, "Give the job JSON first, then the resume JSON"
assert "city" in resume, f"Delete {resume_file.name} and run step 3 again: it has no name, email and city"
applicant = {key: resume.pop(key) for key in ("name", "email", "city")}  # saved in the result, not sent to the AI
assert not jd["needs_review"], f"Resolve the needs_review items in {jd_file.name} first"
requirements = [(group, text) for group in WEIGHTS for text in jd[group]]
assert requirements, "This job JSON has no requirements to score"
numbered = "\n".join(f"{n}. {text}" for n, (_, text) in enumerate(requirements, 1))
eligibility = jd["eligibility_conditions"]
for condition in eligibility:
    print(f"Check eligibility separately (not scored): {condition}")

load_dotenv()
model = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite").with_structured_output(Matches)
answers = model.batch([  # the same question three times
    "Judge each numbered requirement once, using only the applicant details. met: all of it is shown. "
    "partly met: some is shown. not met: none is shown. Compare by meaning, not exact words, but do not treat "
    "related skills as the same (Java is not JavaScript). Check the requested skill level and every required part. "
    "Alternatives or examples are not all needed. For years of experience, count only relevant jobs. "
    "In reason, briefly cite the supporting detail. "
    f"Today is {date.today()}.\n\nRequirements:\n{numbered}\n\nApplicant:\n{json.dumps(resume, indent=2, ensure_ascii=False)}"
] * 3)
runs = [sorted(a.matches, key=lambda m: m.number) for a in answers]
assert all([m.number for m in run] == list(range(1, len(requirements) + 1)) for run in runs), "AI missed or repeated a requirement"
# For each requirement keep the middle of the three results
matches = [sorted(three, key=lambda m: SCORES[m.result])[1] for three in zip(*runs)]
items = [{"group": g, "requirement": t, "score": SCORES[m.result] * WEIGHTS[g], **m.model_dump()} for (g, t), m in zip(requirements, matches)]
percent = round(100 * sum(i["score"] for i in items) / sum(WEIGHTS[g] for g, _ in requirements), 1)
result = {**applicant, "job_title": jd["job_title"],"match_score": percent, "eligibility_to_check": eligibility, "items": items}
output = Path("Match_percentage") / f"{resume_file.stem}__{jd_file.stem}_match.json"
output.parent.mkdir(exist_ok=True)
output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"{resume_file.stem}: {percent}/100\nSaved: {output}")
