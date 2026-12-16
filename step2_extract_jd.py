import json
import sys
from pathlib import Path

import docx2txt
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
from pypdf import PdfReader


# The blank form the AI has to fill in. Each line is one field in the saved JSON,
# and the description tells the AI what belongs there. "| None" means it may be left empty.
class JobDescription(BaseModel):
    job_title: str = Field(description="Title as written in the text. Only if absent, take it from the file name")
    company_name: str | None
    location: str | None
    employment_type: str | None = Field(description="Such as full-time, part-time, internship or contract")
    work_model: str | None = Field(description="Such as on-site, hybrid or remote")
    min_years_experience: float | None = Field(description="Lowest required years of experience; null if none is required")
    experience_details: list[str] = Field(description="Statements about the experience asked for")
    responsibilities: list[str] = Field(description="Work the person will do: tasks, duties, 'what you will do'")
    mandatory_requirements: list[str] = Field(
        description="Skills and qualifications the candidate is expected to have: must, required, essential, 'you bring'"
    )
    preferred_requirements: list[str] = Field(
        description="Helpful but not necessary: preferred, desirable, nice to have, a plus, bonus, ideally"
    )
    eligibility_conditions: list[str] = Field(
        description="Pass/fail conditions other than skills, qualifications or experience: enrollment, work permit, clearance"
    )
    needs_review: list[str] = Field(description="Candidate requirements whose group is unclear")


# The instructions sent to the AI with every job description, mainly on how to sort the requirements
PROMPT = (
    "Extract this job description into the given fields. Judge by meaning and context, not exact words; "
    "example wording is not a complete list. Words about skill level (basic, familiarity, expert) do not decide "
    "importance. A sentence's own wording overrides its section heading. An item in the expected candidate profile "
    "with no importance wording is mandatory. If importance is unclear, use needs_review. Put each requirement in "
    "only one of mandatory_requirements, preferred_requirements, eligibility_conditions or needs_review. "
    "In lists, use one item per line or bullet, copying the original wording and language without bullet symbols. "
    "Split a sentence only if its parts belong in different groups. Ignore marketing, benefits, application "
    "instructions and stray text. Do not guess; use null or an empty list when information is missing."
)

# Read the API key from .env and set up Gemini so that it answers in the form above
load_dotenv()
model =ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite").with_structured_output(JobDescription)
# Pick the files to process and stop early if any of them is missing or of the wrong type
TYPES = (".txt", ".pdf", ".docx")
folder = Path("Job_description")
# A name is looked up in Job_description first, otherwise it is used as a path. No name means all files.
files = [folder / arg if (folder / arg).is_file() else Path(arg) for arg in sys.argv[1:]] or [
    f for f in folder.iterdir() if f.suffix.lower() in TYPES
]
assert files, "No text, PDF or Word files found in the Job_description folder"
for file in files:
    assert file.is_file() and file.suffix.lower() in TYPES, f"Not an existing text, PDF or Word file: {file}"
# Make the folder for the results
output_folder = folder / "job_description_json"
output_folder.mkdir(exist_ok=True)
for file in files:
    # Skip a job description that already has a JSON file (delete that file to extract it again)
    output = output_folder / f"{file.stem}.json"
    if output.exists():
        print(f"Skipped {file.name}: {output} already exists")
        continue
    # Get the plain text out of the PDF, Word or text file (no AI yet)
    if file.suffix.lower() == ".pdf":
        text = "\n".join(p.extract_text() for p in PdfReader(file).pages)
    else:
        text = docx2txt.process(file) if file.suffix.lower() == ".docx" else file.read_text(encoding="utf-8-sig")
    assert text.strip(), f"No text found in {file.name}"
    # Send the text to the AI and save the filled-in form as JSON
    data = {"source_file": file.name, **model.invoke(f"{PROMPT}\n\nFile name: {file.stem}\n\n{text}").model_dump()}
    output.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved: {output}")

    # Checks: items that were reworded, and original lines that were not fully used
    items = [item for value in data.values() if isinstance(value, list) for item in value]
    kept = [" ".join(value.split()) for value in items + [v for v in data.values() if isinstance(v, str)]]
    for item in items:
        if " ".join(item.split()) not in " ".join(text.split()):
            print(f"CHECK, not word for word: {item}")
    for line in text.splitlines():
        clean = " ".join(line.split()).lstrip("•-* ")
        if clean and not any(clean in value for value in kept):
            print(f"CHECK, line not fully used: {clean}")
    if data["needs_review"]:
        print("REVIEW NEEDED: move the needs_review items to the correct group in the JSON")
