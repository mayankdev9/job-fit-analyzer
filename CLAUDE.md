# Job Fit Analyzer — Project Instructions

## What this project is
A Streamlit web app that lets users upload their resume and paste a job description, then uses the Claude API to generate a fit score, strengths, gaps, resume suggestions, and a summary. Built for MOR-531 Applied Product Management at USC Marshall as a Vibe Coding assignment.

## Stack
- **Frontend:** Streamlit (Python)
- **AI:** Anthropic Claude API (claude-opus-4-5)
- **Libraries:** pdfplumber, python-docx, pandas
- **Deployment:** Streamlit Cloud (free tier)

## File structure
```
job-fit-analyzer/
├── app.py              # Main app — all logic lives here
├── requirements.txt    # pdfplumber, python-docx, streamlit, anthropic, pandas
└── CLAUDE.md           # This file
```

## How to run locally
```bash
cd /Users/mayankdev/Documents/Claude/job-fit-analyzer
streamlit run app.py
```
App runs at http://localhost:8501

When running locally, the sidebar shows an API key input box (enter your Anthropic key).
When deployed on Streamlit Cloud, the key is loaded from secrets — no input box shown.

## API Key handling
- **Local:** User enters key manually in sidebar
- **Deployed:** Key stored as `ANTHROPIC_API_KEY` in Streamlit Cloud secrets
- Logic: `api_key = st.secrets.get("ANTHROPIC_API_KEY", None)` — falls back to input if not found

## App structure (app.py)
- **Sidebar** — API key input (local only) + jobs tracked counter + clear tracker button
- **Tab 1 — Analyze a Job**
  - Resume input: file upload (PDF, DOCX, TXT) or paste as text
  - Job description: text area
  - Analyze button → calls Claude API twice:
    1. Main analysis prompt → fit score, strengths, gaps, suggestions, summary
    2. Metadata prompt → extracts company name, job title, pay range from JD
  - Results displayed with color-coded fit score (green ≥75%, yellow ≥50%, red <50%)
  - Auto-saves each result to `st.session_state.tracker`
- **Tab 2 — Job Tracker**
  - Displays all analyzed jobs in a table
  - Columns: Date, Company, Job Title, Pay Range, Fit Score
  - Summary metrics: Jobs Analyzed, Avg Fit Score, Best Fit Score

## Key prompt design decisions
- Prompt explicitly instructs Claude to look for **transferable skills**, not just keyword matches
- Prompt tells Claude NOT to penalize for industry differences unless JD requires it
- Prompt asks Claude to reference actual resume lines in strengths/gaps
- Two separate API calls: one for analysis, one for metadata extraction (company/title/pay)

## Known issues / things to improve
- Session state resets when browser is refreshed (tracker is lost) — future fix: persist to a file or database
- Sidebar "Jobs Tracked" counter shows count from start of current script run, not after append — cosmetic issue only
- Fit score color coding not applied in tracker table (plain dataframe used for pandas 2.x compatibility)

## Deployment (Streamlit Cloud)
- Repo: github.com/[username]/job-fit-analyzer
- Deployed at: [URL to be added after deployment]
- To add API key secret: Streamlit Cloud → App settings → Secrets → add `ANTHROPIC_API_KEY = "sk-ant-..."`

## Assignment context (MOR-531)
- **Course:** Applied Product Management, USC Marshall
- **Assignment:** Individual Assignment 1 — Vibe Coding Exercise
- **Due:** June 4, 2026 at 5:00 PM
- **Platform used:** Claude Code
- **Target audience:** MBA students actively job searching
- **Problem solved:** Tailoring resumes to specific JDs is time-consuming; this tool gives instant, specific feedback
- **Memo required:** Name, title, URL, platform, target audience, problem, description, learnings, next steps, screenshots

## Potential next steps (for memo and future sessions)
1. Auto-rewrite resume bullets to match JD language
2. Cover letter generator based on analysis
3. Multi-JD comparison (paste 3 JDs, see which fits best)
4. ATS keyword scoring
5. Persist tracker across sessions (CSV download or database)
6. Chrome extension to analyze LinkedIn job postings directly
