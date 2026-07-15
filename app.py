import re
import streamlit as st
import PyPDF2
from io import BytesIO
from openai import OpenAI
from web_search import search_and_format, is_searxng_available

# ── Local Ollama client ──
client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
MODEL = "llama3.2"

# ── Page Config ──
st.set_page_config(
    page_title="TalentTune-Lite",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ──
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap');
.stApp { font-family: 'Inter', sans-serif; }
.hero {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 2rem 2.5rem; border-radius: 16px; margin-bottom: 2rem;
    color: white; text-align: center;
}
.hero h1 { margin:0; font-size:2.4rem; font-weight:800; letter-spacing:-0.5px; }
.hero p  { margin:0.4rem 0 0; opacity:0.9; font-size:1.05rem; }
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
}
section[data-testid="stSidebar"] .stMarkdown { color: #d0d0e0; }
.search-badge {
    display: inline-block; padding: 4px 12px; border-radius: 20px;
    font-size: 0.8rem; font-weight: 600; margin: 4px 0;
}
.search-on  { background: #00c853; color: white; }
.search-off { background: #ff5252; color: white; }
</style>
""", unsafe_allow_html=True)

# ── Header ──
st.markdown("""
<div class="hero">
    <h1>🎯 TalentTune-Lite</h1>
    <p>Fully Local AI Resume Screening &amp; Mock Interview — Powered by Ollama + Llama 3.2 + SearXNG 🌐</p>
</div>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════
# SESSION STATE
# ═══════════════════════════════════════════════════════════════════════════
DEFAULTS = {
    "recruiter_done": False,
    "recruiter_analysis": None,
    "questions": [],
    "current_q_idx": 0,
    "chat_history": [],
    "interview_complete": False,
    "evaluation_result": None,
    "resume_text": None,
    "web_search_context": None,
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ═══════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### 📄 Resume")
    uploaded_file = st.file_uploader("Upload PDF", type=["pdf"])
    st.markdown("---")

    st.markdown("### 📋 Job Description")
    job_description = st.text_area(
        "Paste JD here",
        height=200,
        placeholder="e.g. Looking for a GenAI Intern with Python, ML, RAG…",
    )
    st.markdown("---")

    # ── SearXNG Web Search Toggle ──
    st.markdown("### 🌐 Web Search (SearXNG)")
    searxng_available = is_searxng_available()

    if searxng_available:
        st.markdown('<span class="search-badge search-on">● SearXNG Connected</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="search-badge search-off">● SearXNG Offline</span>', unsafe_allow_html=True)

    enable_search = st.toggle(
        "Enable live web search",
        value=searxng_available,
        disabled=not searxng_available,
        help="Fetches latest info from the web so agents use current data instead of outdated training knowledge."
    )

    if not searxng_available:
        st.caption("⚠️ SearXNG not reachable. Start it with:\n`docker run -d -p 8080:8080 searxng/searxng`")

    st.markdown("---")

    analyze_btn = st.button("🔍 Analyze Resume", use_container_width=True, type="primary")

    if st.session_state["recruiter_done"]:
        if st.button("🔄 Start Over", use_container_width=True):
            for k, v in DEFAULTS.items():
                st.session_state[k] = v
            st.rerun()

    st.markdown("---")
    st.caption("🖥️ Running locally via Ollama — no cloud API keys needed.")

# ═══════════════════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════════════════
def extract_pdf(file_bytes) -> str:
    """Extract text from an in-memory PDF."""
    try:
        reader = PyPDF2.PdfReader(BytesIO(file_bytes))
        pages = [p.extract_text() or "" for p in reader.pages]
        text = "\n".join(pages).strip()
        if not text:
            st.error("⚠️ No text found in the PDF (it may be scanned / image-based).")
            st.stop()
        return text
    except Exception as e:
        st.error(f"⚠️ PDF read error: {e}")
        st.stop()


def ask_llm(prompt: str) -> str:
    """Send a prompt to the local Ollama Llama 3.2 model via the OpenAI-compatible API."""
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
        )
        return response.choices[0].message.content
    except Exception as e:
        err = str(e).lower()
        if "connection" in err or "refused" in err or "urlopen" in err:
            st.error(
                "🔌 **Cannot connect to Ollama.**\n\n"
                "Make sure the Ollama server is running:\n"
                "```\nollama serve\n```\n"
                "Then verify the model is pulled:\n"
                "```\nollama pull llama3.2\n```"
            )
        else:
            st.error(f"⚠️ LLM error: {e}")
        st.stop()


def fetch_web_context(job_description: str) -> str:
    """
    Search the web for latest information related to the job description.
    Returns formatted search results string, or empty string if disabled/failed.
    """
    if not enable_search:
        return ""

    # Extract key terms from JD for smarter search
    jd_short = job_description[:200]

    search_queries = [
        f"latest skills required {jd_short} 2025 2026",
        f"current interview questions trends {jd_short}",
    ]

    all_results = []
    for query in search_queries:
        result = search_and_format(query, num_results=3)
        if result:
            all_results.append(result)

    return "\n\n".join(all_results)

# ═══════════════════════════════════════════════════════════════════════════
# PHASE 1 — RECRUITER AGENT
# ═══════════════════════════════════════════════════════════════════════════
if analyze_btn and not st.session_state["recruiter_done"]:
    if not uploaded_file:
        st.warning("📎 Upload your resume PDF first.")
        st.stop()
    if not job_description.strip():
        st.warning("📋 Paste the Job Description first.")
        st.stop()

    resume_text = extract_pdf(uploaded_file.read())
    st.session_state["resume_text"] = resume_text

    # ── Fetch live web context ──
    web_context = ""
    if enable_search:
        with st.spinner("🌐 Searching the web for latest industry trends…"):
            web_context = fetch_web_context(job_description)
            st.session_state["web_search_context"] = web_context

    # ── Agent 1: Recruiter ──
    with st.spinner("🤖 Agent 1 (Recruiter) is analyzing your resume…"):
        recruiter_prompt = (
            f"Analyze this resume against this job description. "
            f"List the candidate's strengths and missing skills.\n\n"
            f"Resume:\n{resume_text}\n\n"
            f"Job Description:\n{job_description}"
        )

        # Inject web search results if available
        if web_context:
            recruiter_prompt += (
                f"\n\n--- IMPORTANT: USE THE FOLLOWING LIVE WEB SEARCH RESULTS ---\n"
                f"Use this up-to-date information to provide current and accurate analysis. "
                f"Reference latest trends, tools, and skills that are in demand RIGHT NOW "
                f"(not from your training data which may be outdated).\n\n"
                f"{web_context}"
            )

        analysis = ask_llm(recruiter_prompt)
        st.session_state["recruiter_analysis"] = analysis

    # ── Agent 2: Question Generator ──
    with st.spinner("🤖 Agent 2 (Question Generator) is preparing your interview…"):
        question_prompt = (
            f"Based on this recruiter analysis, generate exactly 5 tough "
            f"technical interview questions targeting the candidate's missing "
            f"skills. Separate each question using exactly the characters '|||'. "
            f"Do not use newlines or numbers between questions.\n\n"
            f"Recruiter analysis:\n{analysis}"
        )

        # Inject web context for current questions
        if web_context:
            question_prompt += (
                f"\n\n--- IMPORTANT: USE THESE LIVE WEB RESULTS ---\n"
                f"Generate questions that reflect CURRENT industry standards and "
                f"latest technologies (2024-2026), not outdated concepts.\n\n"
                f"{web_context}"
            )

        raw = ask_llm(question_prompt)
        questions = [q.strip() for q in raw.split("|||") if q.strip()]
        # Fallback: line-split if ||| parsing failed
        if len(questions) < 3:
            questions = [
                q.strip().lstrip("0123456789.)- ")
                for q in raw.strip().split("\n")
                if q.strip() and len(q.strip()) > 10
            ]
        st.session_state["questions"] = questions[:5]
        st.session_state["current_q_idx"] = 0
        st.session_state["chat_history"] = []
        st.session_state["interview_complete"] = False
        st.session_state["evaluation_result"] = None
        st.session_state["recruiter_done"] = True

    st.rerun()

# ═══════════════════════════════════════════════════════════════════════════
# DISPLAY — Recruiter Analysis
# ═══════════════════════════════════════════════════════════════════════════
if st.session_state["recruiter_analysis"]:
    st.markdown("### 📋 Agent 1 — Recruiter Analysis")

    # Show web search indicator
    if st.session_state.get("web_search_context"):
        st.success("🌐 **Web-Enhanced Analysis** — This analysis includes latest information from the web.")
    else:
        st.caption("📴 Analysis based on LLM training data only (web search was off).")

    st.info(st.session_state["recruiter_analysis"])

# ═══════════════════════════════════════════════════════════════════════════
# PHASE 3 — INTERACTIVE INTERVIEW
# ═══════════════════════════════════════════════════════════════════════════
if st.session_state["questions"] and not st.session_state["interview_complete"]:
    st.markdown("---")
    st.markdown("### 💬 Agent 3 — Mock Interview")

    total = len(st.session_state["questions"])
    idx = st.session_state["current_q_idx"]
    st.progress(idx / total, text=f"Question {min(idx + 1, total)} of {total}")

    # Render chat so far
    for msg in st.session_state["chat_history"]:
        with st.chat_message(msg["role"], avatar="🤖" if msg["role"] == "assistant" else "👤"):
            st.markdown(msg["content"])

    # Post next question if needed
    if idx < total:
        q_text = st.session_state["questions"][idx]
        if (
            not st.session_state["chat_history"]
            or st.session_state["chat_history"][-1]["role"] != "assistant"
        ):
            st.session_state["chat_history"].append(
                {"role": "assistant", "content": f"**Q{idx + 1}:** {q_text}"}
            )
            st.rerun()

        answer = st.chat_input(f"Your answer to Q{idx + 1}…")
        if answer:
            st.session_state["chat_history"].append({"role": "user", "content": answer})
            st.session_state["current_q_idx"] += 1
            if st.session_state["current_q_idx"] >= total:
                st.session_state["interview_complete"] = True
            st.rerun()

# ═══════════════════════════════════════════════════════════════════════════
# PHASE 4 — EVALUATOR AGENT
# ═══════════════════════════════════════════════════════════════════════════
if st.session_state["interview_complete"] and st.session_state["evaluation_result"] is None:
    transcript = ""
    for msg in st.session_state["chat_history"]:
        if msg["role"] == "assistant":
            transcript += f"\n{msg['content']}\n"
        else:
            transcript += f"Candidate Answer: {msg['content']}\n"

    with st.spinner("🤖 Agent 4 (Evaluator) is grading your responses…"):
        eval_prompt = (
            "You are a strict Hiring Manager. Grade this interview transcript. "
            "Provide constructive feedback and a final 'Recruitment Probability "
            "Score' out of 100%. Write the score on its own line in the exact "
            f"format: SCORE: <number>\n\nTranscript:\n{transcript}"
        )

        # Inject web context for fact-checking answers
        web_context = st.session_state.get("web_search_context", "")
        if web_context:
            eval_prompt += (
                f"\n\n--- REFERENCE: LATEST WEB INFORMATION ---\n"
                f"Use this to fact-check the candidate's technical claims "
                f"and evaluate if their knowledge is current.\n\n"
                f"{web_context}"
            )

        result = ask_llm(eval_prompt)
        st.session_state["evaluation_result"] = result
    st.rerun()

# ═══════════════════════════════════════════════════════════════════════════
# DISPLAY — Evaluation Results
# ═══════════════════════════════════════════════════════════════════════════
if st.session_state["evaluation_result"]:
    # Show transcript
    if st.session_state["chat_history"]:
        st.markdown("---")
        st.markdown("### 💬 Interview Transcript")
        for msg in st.session_state["chat_history"]:
            with st.chat_message(msg["role"], avatar="🤖" if msg["role"] == "assistant" else "👤"):
                st.markdown(msg["content"])

    st.markdown("---")
    eval_text = st.session_state["evaluation_result"]

    # Extract numeric score
    match = re.search(r"SCORE:\s*(\d+)", eval_text)
    score = int(match.group(1)) if match else None

    st.markdown("### 🎯 Agent 4 — Final Evaluation")
    if score is not None:
        c1, c2, c3 = st.columns(3)
        c1.metric("Recruitment Score", f"{score}%")
        c2.metric("Questions Asked", len(st.session_state["questions"]))
        verdict = (
            "✅ Strong Candidate" if score >= 70
            else "⚠️ Needs Improvement" if score >= 40
            else "❌ Not Ready"
        )
        c3.metric("Verdict", verdict)
        st.progress(score / 100)

    clean_text = re.sub(r"SCORE:\s*\d+", "", eval_text).strip()
    with st.expander("📝 Detailed Feedback", expanded=True):
        st.markdown(clean_text)

# ═══════════════════════════════════════════════════════════════════════════
# EMPTY STATE
# ═══════════════════════════════════════════════════════════════════════════
if not st.session_state["recruiter_done"]:
    st.markdown("---")
    c1, c2, c3, c4 = st.columns(4)
    c1.success("**📄 Step 1** — Upload your Resume (PDF) and paste the Job Description in the sidebar.")
    c2.success("**🌐 Step 2** — Make sure SearXNG is running for latest web data.")
    c3.success("**🔍 Step 3** — Click *Analyze Resume* to get AI-powered gap analysis.")
    c4.success("**💬 Step 4** — Complete a 5-question mock interview and get your recruitment score.")

# ── Footer ──
st.markdown("---")
st.caption("Built with ❤️ using Streamlit & Ollama (Llama 3.2) & SearXNG — TalentTune-Lite · Fully Local, No Cloud APIs")
