1. [Overview](#1-overview)
2. [Repository Layout](#2-repository-layout)
3. [Module Reference](#3-module-reference)
   - [app.py](#31-apppy--streamlit-web-application)
   - [web_search.py](#32-web_searchpy--searxng-integration)
   - [main.py](#33-mainpy--legacy-cli-gemini-version)
4. [Session State Reference](#4-session-state-reference)
5. [Agent Pipeline — Detailed Flow](#5-agent-pipeline--detailed-flow)
6. [Web Search Integration](#6-web-search-integration)
7. [Prompt Engineering](#7-prompt-engineering)
8. [Configuration & Environment](#8-configuration--environment)
9. [Dependencies](#9-dependencies)
10. [Known Limitations & Future Work](#10-known-limitations--future-work)

---

## 1. Overview

TalentTune-Lite is a **fully local**, privacy-preserving AI recruitment tool built on:

| Concern | Solution |
|---|---|
| LLM inference | Ollama serving Llama 3.2 at `http://localhost:11434` |
| LLM API compatibility | `openai` Python SDK pointed at Ollama's OpenAI-compatible endpoint |
| Live knowledge | SearXNG (self-hosted Docker container) queried via REST |
| UI | Streamlit single-page app with session state |
| PDF text extraction | PyPDF2 |

There are **two independent entry points**:

| File | Mode | LLM Backend | Interface |
|---|---|---|---|
| `app.py` | Production | Ollama + Llama 3.2 (local) | Streamlit web UI |
| `main.py` | Legacy / CLI | Google Gemini API (cloud) | Terminal (`input()`) |

---

## 2. Repository Layout

```text
multi_agent_Resume_Reviewer/
│
├── app.py              # Streamlit app — primary entry point
├── web_search.py       # SearXNG client module
├── main.py             # Legacy CLI (Gemini API)
│
├── requirements.txt    # pip dependencies
├── .env                # Runtime secrets & config (git-ignored)
├── .env.example        # Template — copy to .env
├── .gitignore          # Excludes venv/, .env, __pycache__, *.pdf
│
├── LICENSE             # MIT © 2026 Mohamed Suhail
├── README.md           # User-facing quick-start guide
└── resume.pdf          # Test resume (git-ignored, not committed)
```

---

## 3. Module Reference

### 3.1 `app.py` — Streamlit Web Application

**Entry point:** `streamlit run app.py`

#### Constants

| Name | Value | Description |
|---|---|---|
| `client` | `OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")` | Ollama-compatible OpenAI client |
| `MODEL` | `"llama3.2"` | Ollama model identifier |

#### Helper Functions

---

##### `extract_pdf(file_bytes: bytes) -> str`

Extracts plain text from an in-memory PDF binary.

- **Input:** Raw bytes from `st.file_uploader`
- **Process:** Wraps bytes in `BytesIO`, passes to `PyPDF2.PdfReader`, joins all pages
- **Error handling:**
  - Empty text → `st.error()` + `st.stop()`
  - Read exception → `st.error()` + `st.stop()`
- **Returns:** Stripped plain-text string

---

##### `ask_llm(prompt: str) -> str`

Sends a single-turn prompt to Ollama and returns the response text.

- **Model parameters:** `temperature=0.7`
- **Error handling:** Detects connection/refused/urlopen errors and shows a friendly "Cannot connect to Ollama" message with remediation steps; all other errors show the raw error; both call `st.stop()`
- **Returns:** `response.choices[0].message.content`

---

##### `fetch_web_context(job_description: str) -> str`

Builds two SearXNG queries from the JD and returns formatted results.

- **Queries generated:**
  1. `"latest skills required <jd_first_200_chars> 2025 2026"`
  2. `"current interview questions trends <jd_first_200_chars>"`
- **Results:** 3 results per query, concatenated with double newlines
- **Short-circuits** if `enable_search` is `False`
- **Returns:** Formatted string (may be empty)

---

#### Rendering Phases

The Streamlit script executes top-to-bottom on every interaction. Rendering is guarded by session-state flags:

| Phase | Guard condition | What renders |
|---|---|---|
| **Empty state** | `not recruiter_done` | 4-step how-to cards |
| **Phase 1 trigger** | `analyze_btn and not recruiter_done` | Spinner → calls Agents 1 & 2 → sets state → `st.rerun()` |
| **Recruiter display** | `recruiter_analysis is not None` | Agent 1 analysis info box |
| **Phase 3 — Interview** | `questions and not interview_complete` | Chat messages, progress bar, `st.chat_input` |
| **Phase 4 — Evaluation** | `interview_complete and evaluation_result is None` | Spinner → calls Agent 4 → sets state → `st.rerun()` |
| **Results display** | `evaluation_result is not None` | Transcript replay, score metrics, feedback expander |

---

### 3.2 `web_search.py` — SearXNG Integration

Standalone module; no Streamlit imports. Can be used independently.

#### Configuration

```python
SEARXNG_URL = os.getenv("SEARXNG_URL", "http://localhost:8080")
```

#### Public API

---

##### `search_web(query, num_results=5, categories="general") -> list[dict]`

Queries `GET {SEARXNG_URL}/search` with params:

```
q=<query>&format=json&categories=<categories>
```

Returns up to `num_results` items, each a dict:
```python
{"title": str, "url": str, "content": str}  # content = snippet
```

**Error handling (graceful — returns `[]`):**
- `ConnectionError` — SearXNG not reachable
- `Timeout` — 10-second timeout exceeded
- Any other `Exception`

---

##### `format_search_results(results: list) -> str`

Converts the list from `search_web()` into a formatted text block:

```text
📡 LIVE WEB SEARCH RESULTS (Latest Information):
==================================================

1. <title>
   Source: <url>
   Summary: <content>

==================================================
```

Returns empty string if `results` is empty.

---

##### `search_and_format(query, num_results=5) -> str`

Convenience wrapper: calls `search_web()` then `format_search_results()`. This is the function called by `app.py`.

---

##### `is_searxng_available() -> bool`

Makes a `GET {SEARXNG_URL}/` request with a 5-second timeout. Returns `True` if the status code is 200, `False` otherwise. Called on every Streamlit re-render to update the sidebar status badge.

---

### 3.3 `main.py` — Legacy CLI (Gemini Version)

A terminal-only script. Runs the same conceptual pipeline (Recruiter → Question Generator → Evaluator) using the **Google Gemini API**.

#### Key differences from `app.py`

| Aspect | `app.py` | `main.py` |
|---|---|---|
| LLM | Ollama / Llama 3.2 (local) | Gemini `gemini-3-flash-preview` (cloud) |
| Interface | Streamlit web UI | Terminal `print()` / `input()` |
| Agent count | 4 (includes dedicated Interviewer agent) | 3 (Interviewer is just a `for` loop) |
| Web search | SearXNG integration | Not implemented |
| JD source | Sidebar text area | Hard-coded string in script |
| Resume source | File uploader (in-memory bytes) | `resume.pdf` file path on disk |

#### Authentication

`main.py` reads `GOOGLE_API_KEY` (or `GEMINI_API_KEY` as a fallback) from `.env` and raises `ValueError` if neither is set.

---

## 4. Session State Reference

All state is stored in `st.session_state`. Defaults are declared in the `DEFAULTS` dict at the top of `app.py` and initialised on first load.

| Key | Type | Default | Description |
|---|---|---|---|
| `recruiter_done` | `bool` | `False` | Set to `True` after Agents 1 & 2 complete |
| `recruiter_analysis` | `str \| None` | `None` | Full text output from Agent 1 |
| `questions` | `list[str]` | `[]` | Parsed list of 5 interview questions |
| `current_q_idx` | `int` | `0` | Index of the next unanswered question |
| `chat_history` | `list[dict]` | `[]` | List of `{role, content}` chat messages |
| `interview_complete` | `bool` | `False` | `True` when all questions answered |
| `evaluation_result` | `str \| None` | `None` | Full text output from Agent 4 |
| `resume_text` | `str \| None` | `None` | Extracted resume text from the PDF |
| `web_search_context` | `str \| None` | `None` | Concatenated SearXNG results (or `None`) |

**Reset:** Clicking "🔄 Start Over" sets all keys back to their defaults and calls `st.rerun()`.

---

## 5. Agent Pipeline — Detailed Flow

```text
User clicks "Analyze Resume"
         │
         ▼
[GUARD] uploaded_file and job_description present?
         │ No → st.warning + st.stop
         │ Yes
         ▼
extract_pdf(uploaded_file.read()) → resume_text
         │
         ▼
[WEB SEARCH] enable_search?
         │ Yes → fetch_web_context(job_description) → web_context
         │ No  → web_context = ""
         │
         ▼
╔══════════════════════════════════╗
║  AGENT 1: RECRUITER              ║
║  Prompt = resume + JD + web_ctx  ║
║  ask_llm() → recruiter_analysis  ║
╚══════════════════════════════════╝
         │
         ▼
╔══════════════════════════════════╗
║  AGENT 2: QUESTION GENERATOR     ║
║  Prompt = analysis + web_ctx     ║
║  ask_llm() → raw questions       ║
║  Split on "|||" (fallback: \n)   ║
║  Take first 5                    ║
╚══════════════════════════════════╝
         │
         ▼
State updated → st.rerun()

User answers each question via st.chat_input
         │ (current_q_idx increments per answer)
         │ (interview_complete = True when idx >= 5)
         ▼
╔══════════════════════════════════╗
║  AGENT 4: EVALUATOR              ║
║  Prompt = transcript + web_ctx   ║
║  ask_llm() → eval with SCORE:N   ║
║  Regex: SCORE:\s*(\d+)           ║
╚══════════════════════════════════╝
         │
         ▼
Display: score metric, verdict, feedback expander
```

> **Note:** Agents are numbered 1, 2, 3 (Interviewer), and 4 (Evaluator) in the UI labels, but Agent 3 is the human interaction loop — not an LLM call.

---

## 6. Web Search Integration

### How it enriches agent prompts

When `enable_search=True` and SearXNG is reachable, `fetch_web_context()` appends a clearly delimited block to **every agent prompt**:

```text
--- IMPORTANT: USE THE FOLLOWING LIVE WEB SEARCH RESULTS ---
Use this up-to-date information to provide current and accurate analysis.
Reference latest trends, tools, and skills that are in demand RIGHT NOW
(not from your training data which may be outdated).

📡 LIVE WEB SEARCH RESULTS (Latest Information):
==================================================
1. <title>
   Source: <url>
   Summary: <snippet>
...
==================================================
```

### Queries per run (when enabled)

Two queries are run per analysis:
1. `"latest skills required <jd_excerpt> 2025 2026"` — skill-focused
2. `"current interview questions trends <jd_excerpt>"` — interview-focused

Each query fetches 3 results → up to 6 search results total injected into Agent 1 and Agent 2 prompts. The same cached `web_search_context` from session state is also injected into the Agent 4 (Evaluator) prompt for fact-checking.

### SearXNG JSON API requirement

SearXNG returns JSON only when the `json` output format is explicitly enabled in `settings.yml`. The README setup step does this via:

```bash
docker exec -it searxng sh -c "sed -i 's/- html/- html\n    - json/' /etc/searxng/settings.yml"
```

Without this, SearXNG returns `403 Forbidden` for JSON requests.

---

## 7. Prompt Engineering

### Agent 1 — Recruiter

```text
Analyze this resume against this job description.
List the candidate's strengths and missing skills.

Resume:
<resume_text>

Job Description:
<job_description>

[Optional web context block]
```

### Agent 2 — Question Generator

```text
Based on this recruiter analysis, generate exactly 5 tough
technical interview questions targeting the candidate's missing
skills. Separate each question using exactly the characters '|||'.
Do not use newlines or numbers between questions.

Recruiter analysis:
<recruiter_analysis>

[Optional web context block]
```

**Parsing strategy:**
1. Split on `|||`
2. Strip whitespace, filter empty strings
3. If fewer than 3 questions: fall back to newline-split, stripping leading `0-9.)- ` characters and keeping lines longer than 10 characters
4. Slice to first 5

### Agent 4 — Evaluator

```text
You are a strict Hiring Manager. Grade this interview transcript.
Provide constructive feedback and a final 'Recruitment Probability
Score' out of 100%. Write the score on its own line in the exact
format: SCORE: <number>

Transcript:
<full_transcript>

[Optional web context block for fact-checking]
```

**Score extraction:** `re.search(r"SCORE:\s*(\d+)", eval_text)` → integer.  
**Verdict logic:**
- `score >= 70` → ✅ Strong Candidate
- `score >= 40` → ⚠️ Needs Improvement
- `score < 40`  → ❌ Not Ready

---

## 8. Configuration & Environment

### `.env` file

```env
# SearXNG instance URL (default shown)
SEARXNG_URL=http://localhost:8080

# Google Gemini API key — only required for main.py (CLI legacy mode)
GOOGLE_API_KEY=your_google_api_key_here
```

### Ollama endpoint

Configured directly in `app.py` (not via `.env`):

```python
client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
MODEL = "llama3.2"
```

To switch models, change `MODEL` to any model you have pulled (e.g., `"mistral"`, `"llama3.1"`).

### Streamlit configuration

No `/.streamlit/settings.toml` is committed. Default Streamlit config applies. The app uses `layout="wide"` and `initial_sidebar_state="expanded"`.

---

## 9. Dependencies

From `requirements.txt`:

| Package | Purpose |
|---|---|
| `streamlit` | Web framework, UI components, session state |
| `openai` | OpenAI-compatible SDK used to call Ollama |
| `PyPDF2` | PDF text extraction |
| `python-dotenv` | Loads `.env` into `os.environ` |
| `google-genai` | Google Gemini SDK — used only in `main.py` |
| `requests` | HTTP calls to SearXNG REST API |

Install with:

```powershell
pip install -r requirements.txt
```

---

## 10. Known Limitations & Future Work

### Current Limitations

| Area | Limitation |
|---|---|
| **PDF support** | Scanned / image-based PDFs yield no text; OCR not implemented |
| **Model** | Hard-coded to `llama3.2`; no in-UI model selector |
| **Question count** | Always targets 5 questions; not configurable by user |
| **Web search** | Queries are pre-defined patterns, not dynamic per JD |
| **Concurrency** | No multi-user support (single Streamlit session) |
| **Ollama URL** | Not configurable via `.env`; requires code change |
| **`main.py` model** | Uses `gemini-3-flash-preview` which may be deprecated |
| **No persistence** | Session state is in-memory only; results lost on page refresh |

### Suggested Improvements

- [ ] Add `.streamlit/secrets.toml` support for Ollama base URL
- [ ] Expose model name and question count as sidebar controls
- [ ] Add OCR fallback for scanned PDFs (e.g., `pytesseract`)
- [ ] Persist evaluation results to a local SQLite database
- [ ] Support multi-model comparison (run analysis with two models)
- [ ] Add a "Download Report" button to export the evaluation as PDF
- [ ] Implement streaming responses from Ollama for faster perceived performance
- [ ] Add Docker Compose file to orchestrate SearXNG + the Streamlit app together

---

*Documentation generated July 2026 for TalentTune-Lite v1.0 (MIT License)*