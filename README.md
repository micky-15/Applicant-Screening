# Applicant Screening with AI

This project finds the best candidates for a job and gives them a first interview with an AI.

![How the project works](project_overview.svg)

## How it works

1. **Read** – AI reads the job description and the resumes.
2. **Match** – AI checks each resume against the job's requirements and gives a score.
3. **Shortlist** – Candidates scoring above 50% are saved to a list.
4. **Invite** – Each of them gets an email with a personal, one-time interview code.
5. **Interview** – The candidate opens a web page and speaks with an AI interviewer.
6. **Report** – HR gets an email with the transcript and where the video is saved.

## Built with

Python, LangChain, Google Gemini, LiveKit, Gmail

## How to run

Install the packages:

```bash
pip install -r requirements.txt
```

Create a `.env` file with these values:

```
GOOGLE_API_KEY=
LIVEKIT_URL=
LIVEKIT_API_KEY=
LIVEKIT_API_SECRET=
GMAIL_ADDRESS=
GMAIL_APP_PASSWORD=
HR_EMAIL=
INTERVIEW_URL=http://localhost:8000
```

Put job descriptions in `Job_description/` and resumes in `Resume/`, then run:

```bash
python step2_extract_jd.py
python step3_extract_resumes.py
python step4_match.py <job.json> <resume.json>   # once per resume
python step5_shortlist.py
python step6a_create_links.py
python step6b_send_invitations.py
```

For the interview, run these two in separate terminals:

```bash
python step6c_interview_test.py dev
python step6c_candidate_page.py
```

> The interview currently asks one test question for a Software QA Engineer role, and the page runs on your own computer (`localhost`).
