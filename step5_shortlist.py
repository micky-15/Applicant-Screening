import csv
import json
from pathlib import Path

THRESHOLD = 50  # candidates with a match score above this number are shortlisted

# Read every result file that step 4 saved
results = [json.loads(f.read_text(encoding="utf-8")) for f in Path("Match_percentage").glob("*_match.json")]
assert results, "No match files found in the Match_percentage folder"
# Keep the candidates above the threshold, best score first
shortlist = sorted((r for r in results if r["match_score"] > THRESHOLD), key=lambda r: -r["match_score"])

# Save them in one file that opens in Excel (rebuilt from scratch on every run)
output = Path("Shortlisted_candidates/shortlisted_candidates.csv")
output.parent.mkdir(exist_ok=True)
with output.open("w", newline="", encoding="utf-8-sig") as file:
    writer = csv.writer(file)
    writer.writerow(["name", "email", "job_title", "match_percentage"])
    writer.writerows([r["name"], r["email"], r["job_title"], r["match_score"]] for r in shortlist)
print(f"{len(shortlist)} of {len(results)} candidates are above {THRESHOLD}%\nSaved: {output}")
