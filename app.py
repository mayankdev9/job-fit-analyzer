import streamlit as st
import anthropic
import pdfplumber
import docx
import io
import pandas as pd
from datetime import date

# --- Page Config ---
st.set_page_config(
    page_title="Job Fit Analyzer",
    page_icon="🎯",
    layout="centered"
)

# --- Session State Init ---
if "tracker" not in st.session_state:
    st.session_state.tracker = []

# --- Helper: Extract text from uploaded file ---
def extract_text(uploaded_file):
    if uploaded_file is None:
        return ""
    file_type = uploaded_file.type
    if file_type == "application/pdf":
        with pdfplumber.open(io.BytesIO(uploaded_file.read())) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    elif file_type in [
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword"
    ]:
        doc = docx.Document(io.BytesIO(uploaded_file.read()))
        return "\n".join(para.text for para in doc.paragraphs)
    elif file_type == "text/plain":
        return uploaded_file.read().decode("utf-8")
    return ""

# --- API Key: use secret if deployed, fallback to input for local dev ---
api_key = st.secrets.get("ANTHROPIC_API_KEY", None)

with st.sidebar:
    if not api_key:
        st.markdown("### 🔑 API Key")
        api_key = st.text_input(
            "Anthropic API Key",
            type="password",
            placeholder="sk-ant-api03-...",
            help="Your key is never stored. It's only used for this session."
        )
        if api_key:
            st.success("API key entered ✅")
        else:
            st.warning("Please enter your API key to get started.")
    else:
        st.success("API key loaded ✅")

    st.divider()
    st.markdown(f"### 📊 Jobs Tracked: **{len(st.session_state.tracker)}**")
    if st.session_state.tracker:
        if st.button("🗑️ Clear Tracker", use_container_width=True):
            st.session_state.tracker = []
            st.rerun()

# --- Tabs ---
tab1, tab2 = st.tabs(["🎯 Analyze a Job", "📊 My Job Tracker"])

# ─────────────────────────────────────────
# TAB 1 — ANALYZER
# ─────────────────────────────────────────
with tab1:
    st.title("🎯 Job Fit Analyzer")
    st.subheader("Upload your resume and paste a job description — get your fit score instantly.")
    st.divider()

    # Resume Input
    st.markdown("### 📄 Your Resume")
    resume_input_method = st.radio(
        "How would you like to provide your resume?",
        ["Upload a file (PDF, Word, TXT)", "Paste as text"],
        horizontal=True
    )

    resume_text = ""
    if resume_input_method == "Upload a file (PDF, Word, TXT)":
        uploaded_resume = st.file_uploader(
            "Upload your resume",
            type=["pdf", "docx", "doc", "txt"],
            label_visibility="collapsed"
        )
        if uploaded_resume:
            resume_text = extract_text(uploaded_resume)
            st.success(f"✅ Resume uploaded: {uploaded_resume.name}")
    else:
        resume_text = st.text_area(
            "Paste your resume here",
            placeholder="Paste your full resume text here...",
            height=250,
            label_visibility="collapsed"
        )

    st.divider()

    # JD Input
    st.markdown("### 💼 Job Description")
    job_description = st.text_area(
        "Paste the job description",
        placeholder="Paste the job description here...",
        height=250,
        label_visibility="collapsed"
    )

    st.divider()

    # Analyze Button
    analyze_clicked = st.button("Analyze My Fit →", type="primary", use_container_width=True)

    if analyze_clicked:
        if not api_key:
            st.error("Please enter your Anthropic API key in the sidebar.")
        elif not resume_text:
            st.error("Please upload or paste your resume.")
        elif not job_description:
            st.error("Please paste the job description.")
        else:
            with st.spinner("Analyzing your fit... this takes about 15 seconds."):
                client = anthropic.Anthropic(api_key=api_key)

                # --- Main analysis prompt ---
                analysis_prompt = f"""
You are a senior recruiter and career coach with 20 years of experience. Your job is to do a deep, nuanced analysis of how well a candidate fits a job description.

IMPORTANT RULES:
1. Look for TRANSFERABLE skills — if a candidate has done something functionally equivalent, credit them for it even if the exact term isn't used. For example, "demand planning + production scheduling + inventory alignment" is functionally equivalent to "S&OP experience".
2. Do NOT penalize for industry differences unless the JD explicitly requires a specific industry.
3. Read the ENTIRE resume carefully before scoring. Do not miss bullet points or project descriptions.
4. Be specific — reference actual lines from the resume when identifying strengths or gaps.
5. Be honest but fair. A 62% score should reflect genuine gaps, not just missing buzzwords.

Return your analysis in exactly this format:

FIT SCORE: [a number from 0 to 100]%

STRENGTHS:
- [specific strength with direct quote or reference from resume mapped to JD requirement]
- [strength 2]
- [strength 3]
- [strength 4 if applicable]

GAPS:
- [genuine gap — something truly missing, not just a different label for the same skill]
- [gap 2]
- [gap 3 if applicable]

SUGGESTIONS:
- [specific, actionable suggestion — e.g. "reframe X bullet to explicitly mention S&OP" rather than "get certified"]
- [suggestion 2]
- [suggestion 3]

SUMMARY:
[2-3 sentence honest and encouraging summary. Acknowledge transferable strengths. Be specific about what would make this candidate more competitive.]

---
RESUME:
{resume_text}

---
JOB DESCRIPTION:
{job_description}
"""

                # --- Metadata extraction prompt ---
                meta_prompt = f"""
Extract the following details from this job description. Return ONLY these 3 lines, nothing else:

COMPANY: [company name, or "Not specified"]
JOB TITLE: [job title]
PAY: [salary range if mentioned, or "Not specified"]

JOB DESCRIPTION:
{job_description}
"""

                try:
                    # Run both calls
                    analysis_msg = client.messages.create(
                        model="claude-opus-4-5",
                        max_tokens=1024,
                        messages=[{"role": "user", "content": analysis_prompt}]
                    )
                    meta_msg = client.messages.create(
                        model="claude-opus-4-5",
                        max_tokens=100,
                        messages=[{"role": "user", "content": meta_prompt}]
                    )

                    response = analysis_msg.content[0].text
                    meta_response = meta_msg.content[0].text

                    # Parse metadata
                    company, job_title, pay = "N/A", "N/A", "N/A"
                    for line in meta_response.strip().split("\n"):
                        if line.startswith("COMPANY:"):
                            company = line.replace("COMPANY:", "").strip()
                        elif line.startswith("JOB TITLE:"):
                            job_title = line.replace("JOB TITLE:", "").strip()
                        elif line.startswith("PAY:"):
                            pay = line.replace("PAY:", "").strip()

                    # Parse fit score
                    fit_score = "N/A"
                    for line in response.split("\n"):
                        if line.startswith("FIT SCORE:"):
                            fit_score = line.replace("FIT SCORE:", "").strip()
                            break

                    # Save to tracker
                    st.session_state.tracker.append({
                        "Date": date.today().strftime("%b %d, %Y"),
                        "Company": company,
                        "Job Title": job_title,
                        "Pay Range": pay,
                        "Fit Score": fit_score,
                    })

                except Exception as e:
                    st.error(f"Something went wrong: {e}")
                    st.stop()

            # Display Results
            st.divider()
            st.subheader("📊 Your Results")

            # Fit score
            for line in response.split("\n"):
                if line.startswith("FIT SCORE:"):
                    score_text = line.replace("FIT SCORE:", "").strip()
                    try:
                        score_num = int("".join(filter(str.isdigit, score_text)))
                        if score_num >= 75:
                            st.success(f"🎯 Fit Score: {score_text}")
                        elif score_num >= 50:
                            st.warning(f"🎯 Fit Score: {score_text}")
                        else:
                            st.error(f"🎯 Fit Score: {score_text}")
                    except:
                        st.info(f"🎯 {score_text}")
                    break

            # Sections
            sections = response.split("\n\n")
            for section in sections:
                if section.startswith("FIT SCORE:"):
                    continue
                elif section.startswith("STRENGTHS:"):
                    st.markdown("### ✅ Strengths")
                    st.markdown(section.replace("STRENGTHS:", "").strip())
                elif section.startswith("GAPS:"):
                    st.markdown("### ⚠️ Gaps")
                    st.markdown(section.replace("GAPS:", "").strip())
                elif section.startswith("SUGGESTIONS:"):
                    st.markdown("### 💡 Suggestions to Improve Your Resume")
                    st.markdown(section.replace("SUGGESTIONS:", "").strip())
                elif section.startswith("SUMMARY:"):
                    st.markdown("### 📝 Summary")
                    st.info(section.replace("SUMMARY:", "").strip())

            st.success("✅ This job has been added to your Job Tracker! Check the 📊 tab.")

# ─────────────────────────────────────────
# TAB 2 — JOB TRACKER
# ─────────────────────────────────────────
with tab2:
    st.title("📊 My Job Tracker")
    st.subheader("A running log of every job you've analyzed.")
    st.divider()

    if not st.session_state.tracker:
        st.info("No jobs analyzed yet. Go to the **🎯 Analyze a Job** tab to get started!")
    else:
        df = pd.DataFrame(st.session_state.tracker)

        # Summary stats first
        scores = []
        for row in st.session_state.tracker:
            try:
                scores.append(int("".join(filter(str.isdigit, str(row["Fit Score"])))))
            except:
                pass

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Jobs Analyzed", len(st.session_state.tracker))
        with col2:
            st.metric("Avg Fit Score", f"{sum(scores) // len(scores)}%" if scores else "N/A")
        with col3:
            st.metric("Best Fit Score", f"{max(scores)}%" if scores else "N/A")

        st.divider()

        # Plain table — reliable across all pandas versions
        st.dataframe(df, use_container_width=True, hide_index=True, height=400)

# --- Footer ---
st.divider()
st.caption("Built with Claude AI + Streamlit · MOR-531 Applied Product Management · USC Marshall")
