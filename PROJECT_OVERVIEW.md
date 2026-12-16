# Project Overview

A pipeline that scores resumes against a job description, invites the best matches by email, and runs an AI voice interview that a person reviews afterwards. It is a learning project and is not deployed.

## 1. The big picture

```mermaid
flowchart LR
    A["📄 Job description"] --> B["step2<br/>extract requirements"]
    R["📄 Resumes"] --> C["step3<br/>extract details"]
    B --> J[("Job JSON")]
    C --> K[("Resume JSON")]
    J --> D["step4<br/>score every requirement"]
    K --> D
    D --> M[("Match JSON<br/>fit percentage")]
    M --> S["step5<br/>shortlist"]
    S --> L["step6a + 6b<br/>personal links + invitations"]
    L --> U["👤 Candidate"]
    U --> P["step6c<br/>interview page"]
    P <--> LK["LiveKit<br/>video room"]
    LK <--> I["step6c<br/>AI voice interviewer"]
    P --> T[("Recording + transcript")]
    I --> T
    T --> H["👤 HR reviews"]

    G["🧠 Gemini"]
    B -.- G
    C -.- G
    D -.- G
    I -.- G

    classDef store fill:#e8f5e9,stroke:#2e7d32,color:#000
    classDef mine fill:#e3f2fd,stroke:#1565c0,color:#000
    classDef ext fill:#f3e5f5,stroke:#6a1b9a,color:#000
    class A,R,J,K,M,T store
    class B,C,D,S,L,P,I mine
    class G,LK ext
```

🟩 data &nbsp; 🟦 my code (runs on my laptop) &nbsp; 🟪 external services

Steps 2, 3 and 4 and the interviewer call Gemini. Everything else is plain Python.

## 2. Phase A: reading the job description and the resumes (once per file)

```mermaid
flowchart LR
    A["📄 Job description or resume<br/>txt, pdf or docx"] --> B["Read the text<br/>pypdf, docx2txt"]
    B --> C["🧠 Gemini fills a form<br/>Pydantic schema"]
    C --> D[("JSON file")]
    D --> E["Checks<br/>job descriptions only"]
```

| Form | Fields |
|---|---|
| Job description (step 2) | job title, company, location, employment type, work model, years of experience, experience details, responsibilities, **mandatory requirements**, **preferred requirements**, eligibility conditions, needs review |
| Resume (step 3) | name, email, city, skills, total years of experience, work experience, education and certifications, other relevant info |

- A JSON file that already exists is never overwritten (delete it to extract again), so a job and a resume give the same data on every later run.
- `needs_review` collects requirements whose group is unclear, such as mandatory or preferred. Step 4 refuses to run until a person has sorted them.
- Step 2 prints a warning for every extracted item that is not word for word in the document, and for every document line that was not used. The JSON is saved first and the warnings are for a person to read.

## 3. Phase B: scoring one resume

```mermaid
sequenceDiagram
    participant Files as Job JSON + Resume JSON
    participant App as step4 (my code)
    participant LLM as Gemini

    Files->>App: requirements and resume
    Note over App: remove name, email and city<br/>number the requirements
    App->>LLM: the same question, 3 times
    LLM-->>App: met / partly met / not met + a reason (x3)
    Note over App: keep the middle answer per requirement<br/>calculate the percentage in Python
    App-->>Files: match JSON with score, results and reasons
```

The AI judges. Python calculates.

| Result | Points | | Requirement type | Weight |
|---|---|---|---|---|
| met | 1 | | mandatory | 1 |
| partly met | 0.5 | | preferred | 0.2 |
| not met | 0 | | | |

Fit percentage = 100 × points earned ÷ points possible, with each requirement's points multiplied by its weight. With two mandatory requirements (met, partly met) and one preferred requirement (met): (1 + 0.5 + 0.2) ÷ (1 + 1 + 0.2) = **77.3**.

Eligibility conditions such as a work permit are printed for a person to check and are not scored.

### Example output

An excerpt of one real match file (16 requirements, fit percentage 60.2):

| # | Requirement | Result | Reason |
|---|---|---|---|
| 1 | 5+ years of experience in Software Quality Assurance / Software Testing, with strong hands-on experience in test automation. | partly met | Applicant has total 2.5 years of experience which is below the 5+ years requirement, though has experience with Robot Framework for automated tests. |
| 5 | Experience writing, optimizing, and validating SPARQL queries, including validating data accuracy and query results for RDF/knowledge graph-based applications. | not met | No mention of SPARQL queries or RDF/knowledge graph validation. |
| 6 | Hands-on experience with Git and CI/CD tools such as Jenkins, GitLab CI, CircleCI, or equivalent, including integrating automated tests into pipelines. | met | Applicant has hands-on experience with Git and GitLab CI/CD, running automated tests in pipelines. |

## 4. Phase C: shortlist, invitation and interview

```mermaid
sequenceDiagram
    actor Rec as Recruiter
    participant Code as step5, 6a, 6b
    actor Cand as Candidate
    participant Page as step6c page (laptop)
    participant Room as LiveKit room
    participant AI as AI interviewer

    Rec->>Code: run the three scripts
    Note over Code: keep candidates that reach the cutoff<br/>one random code each, valid 3 days
    Code-->>Cand: invitation email with link and code
    Cand->>Page: opens the link, types the code
    Note over Page: code valid, unused and not expired?<br/>mark it used, create a room
    Page-->>Cand: pass for that room only
    Cand->>Room: joins with camera and microphone
    AI->>Room: joins, says it is an AI, asks the question
    Cand->>AI: speaks the answer (through the room)
    Note over AI: saves the transcript after every sentence
    Cand->>Page: sends the recording in small pieces
    Cand->>Page: presses End interview
    Page-->>Cand: thank-you email
    Page-->>Rec: email with transcript and recording location
```

| Script | What it does |
|---|---|
| `step5_shortlist.py` | Reads every match file, keeps the candidates that reach the cutoff (50, set at the top of the script) and saves them, best first, as a CSV |
| `step6a_create_links.py` | Makes one random code per candidate and job, valid for 3 days. Running it again keeps the codes that already exist |
| `step6b_send_invitations.py` | Emails each candidate once. The invitation says the interview is recorded and transcribed |
| `step6c_candidate_page.py` | A small local web server. It checks the code, creates the room and the pass, saves the recording pieces, and emails the candidate and HR when the interview ends |
| `step6c_interview_test.py` | The AI voice interviewer (Gemini Live through LiveKit Agents). It greets, says it is an AI, asks the question, may ask one follow-up and saves the transcript |

| Folder | Contents |
|---|---|
| `Shortlisted_candidates/` | The shortlist CSV |
| `Interview_links/` | `links.json` with each code, its deadline and whether it was invited or used |
| `Interview_recordings/` | One `.webm` video per interview, named after its room |
| `Interview_transcripts/` | One JSON transcript per interview, with the room name in its file name |

## 5. Safeguards

- **A person decides.** Nothing in the pipeline rejects or hires anyone. HR receives the transcript and the recording location by email.
- **Less personal data in scoring.** Step 4 sends the AI the requirements and the resume without name, email and city.
- **Personal, single-use links.** A long random code works once and expires after 3 days. The room pass only opens that candidate's room.
- **Transparency.** The invitation says the interview is recorded and transcribed, and the interviewer says it is an AI.
- **Secrets stay out of the code.** Keys and passwords are read from a `.env` file.

## 6. Status and next steps

| Part | Status |
|---|---|
| Reading job descriptions and resumes into JSON | Built |
| Scoring with reasons and a three-answer vote | Built |
| Shortlist, personal links and invitation emails | Built |
| Interview page, recording and AI voice interviewer | Built |
| Interview questions per job, with target answers | Next |
| Scoring the interview answers against the targets | Next |
| Measuring the scores against a person's judgement on sample resumes, and how much a score moves between runs | Next |

The interview asks one test question today. The scores come from an AI judge, so they can still vary a little between runs even with three answers per requirement.

## 7. Run it

| Step | Command |
|---|---|
| 1 | `python step1_connect.py` |
| 2 | `python step2_extract_jd.py` (all files in `Job_description`, or give one file name) |
| 3 | `python step3_extract_resumes.py` (all files in `Resume`, or give file paths) |
| 4 | `python step4_match.py <job JSON> <resume JSON>` |
| 5 | `python step5_shortlist.py` |
| 6a | `python step6a_create_links.py` |
| 6b | `python step6b_send_invitations.py` |
| 6c | `python step6c_candidate_page.py`, then open `http://localhost:8000` in Chrome or Edge |
| 6c | `python step6c_interview_test.py dev` (with no extra word it starts `console` mode, a microphone test without the web page) |

Settings go in a `.env` file:

| Variable | Used by |
|---|---|
| `GOOGLE_API_KEY` | steps 1 to 4 and the interviewer |
| `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` | the interview page and the interviewer |
| `GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD` | the invitations and the interview page |
| `INTERVIEW_URL` | the invitations (the link in the email) |
| `HR_EMAIL` | the interview page (who receives the transcript) |

Built with Python, LangChain (`langchain-google-genai`) with Gemini 3.5 Flash-Lite, Pydantic, pypdf, docx2txt, python-dotenv, LiveKit (rooms and Agents) with Gemini Live, and Gmail over SMTP.
