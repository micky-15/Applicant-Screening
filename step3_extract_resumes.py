import sys
from datetime import date
from pathlib import Path

import docx2txt
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel
from pypdf import PdfReader


class Resume(BaseModel):
    name: str | None
    email: str | None
    city: str | None
    skills: list[str]
    total_years_experience: float | None
    work_experience: list[str]
    education_and_certifications: list[str]
    other_relevant_info: list[str]


TYPES = (".pdf", ".docx")
files = [Path(arg) for arg in sys.argv[1:]] or [f for f in Path("Resume").iterdir() if f.suffix.lower() in TYPES]
assert files, "No PDF or Word resumes found in the Resume folder"
for file in files:
    assert file.is_file() and file.suffix.lower() in TYPES, f"Not an existing PDF or Word file: {file}"
output_folder = Path("Resume/resumes_json")
output_folder.mkdir(exist_ok=True)

load_dotenv()
model = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite").with_structured_output(Resume)
for file in files:
    output = output_folder / f"{file.stem}.json"
    if output.exists():
        print(f"Skipped {file.name}: already extracted")
        continue
    text =docx2txt.process(file) if file.suffix.lower() == ".docx" else "\n".join(p.extract_text() for p in PdfReader(file).pages)
    assert text.strip(), f"No text found in {file.name}"
    details = model.invoke(
        "Extract resume details for job matching. Use only what is written. Include skills mentioned anywhere. "
        "For work_experience, write one item per job with its title, company, dates and all work details. "
        "Include projects in other_relevant_info. Put the applicant's name, email and current city only in the "
        "name, email and city fields. Leave out phone, street address, age, birth date, gender, nationality, marital status and photo. "
        f"Today is {date.today()}.\n\n{text}"
    )
    output.write_text(details.model_dump_json(indent=2), encoding="utf-8")
    print(f"Saved: {output}")
