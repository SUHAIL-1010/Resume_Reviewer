# 🎯 TalentTune-Lite

> **Fully local, multi-agent AI Resume Screening & Mock Interview system**  
> Powered by **Ollama + Llama 3.2** (GPU via WSL) · **SearXNG** live web search · **Streamlit** UI

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.x-red?logo=streamlit)](https://streamlit.io)
[![Ollama](https://img.shields.io/badge/Ollama-local%20LLM-black?logo=ollama)](https://ollama.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![No Cloud APIs](https://img.shields.io/badge/Cloud%20APIs-None%20Required-green)](#)

---

## 📋 Table of Contents

- [What is TalentTune-Lite?](#-what-is-talenttune-lite)
- [Features](#-features)
- [Architecture](#-architecture)
- [Agent Pipeline](#-agent-pipeline)
- [Tech Stack](#-tech-stack)
- [Prerequisites](#-prerequisites)
- [First-Time Setup](#-first-time-setup)
- [Running the App](#-running-the-app-every-session)
- [How to Use](#-how-to-use)
- [Environment Variables](#-environment-variables)
- [Project Structure](#-project-structure)
- [Troubleshooting](#-troubleshooting)
- [License](#-license)
- [Acknowledgements](#-acknowledgements)

---

## 💡 What is TalentTune-Lite?

TalentTune-Lite is a **privacy-first AI recruitment assistant** that runs entirely on your local machine — no cloud API keys, no data leaving your computer. It uses a **four-agent pipeline** to:

1. Analyse a candidate's resume against a job description
2. Generate targeted technical interview questions
3. Conduct an interactive mock interview
4. Grade the candidate's answers and produce a **Recruitment Probability Score**

An optional **SearXNG** integration lets every agent query the live web, ensuring its knowledge is current rather than limited to Llama 3.2's training cut-off.

> **Legacy alternative:** `main.py` is a CLI version of the same pipeline that uses the **Google Gemini API** instead of Ollama. See the [Project Structure](#-project-structure) section for details.

---

## ✨ Features

| Feature | Description |
|---|---|
| **📄 PDF Resume Upload** | Drag-and-drop PDF upload with automatic text extraction |
| **🔍 Recruiter Agent** | Gap analysis — strengths, missing skills, recommendations |
| **❓ Question Generator Agent** | 5 targeted technical questions based on identified skill gaps |
| **💬 Mock Interview Agent** | Conversational, one-question-at-a-time interview flow |
| **📊 Evaluator Agent** | Grades all answers, gives constructive feedback & a score out of 100% |
| **🌐 Live Web Search** | SearXNG integration injects current web data into every agent prompt |
| **🖥️ Fully Local** | All LLM inference runs on your own GPU via Ollama — zero cloud cost |
| **🔒 Privacy First** | Resume data never leaves your machine |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│                     WINDOWS HOST                    │
│                                                     │
│   📱 Streamlit UI          → localhost:8501         │
│   🌐 SearXNG (Docker)      → localhost:8080         │
│                                                     │
├─────────────────────────────────────────────────────┤
│                    WSL (Ubuntu)                     │
│                                                     │
│   🤖 Ollama Server         → localhost:11434        │
│      └─ Llama 3.2 model (GPU-accelerated)           │
│                                                     │
└─────────────────────────────────────────────────────┘
```

**Data flow:**

```
User (PDF + JD)
      │
      ▼
[app.py — Streamlit]
      │
      ├─► web_search.py ──► SearXNG (Docker) ──► Live Web Results
      │
      ├─► Agent 1: Recruiter   ──► Ollama (Llama 3.2)
      │         └─ Analysis
      │
      ├─► Agent 2: Q-Generator ──► Ollama (Llama 3.2)
      │         └─ 5 Questions
      │
      ├─► Agent 3: Interviewer ──► Human-in-the-Loop (chat UI)
      │         └─ Q&A Transcript
      │
      └─► Agent 4: Evaluator   ──► Ollama (Llama 3.2)
                └─ Score + Feedback
```

---

## 🤖 Agent Pipeline

### Agent 1 — Recruiter
- **Input:** Resume text + Job Description + (optional) live web context  
- **Task:** Identify the candidate's strengths and skill gaps relative to the JD  
- **Output:** Structured analysis displayed in the Streamlit UI  

### Agent 2 — Question Generator
- **Input:** Recruiter analysis + (optional) live web context  
- **Task:** Generate exactly 5 tough technical interview questions targeting the identified gaps. Questions are separated by `|||` in the raw response and then parsed into a list.  
- **Fallback:** If `|||` parsing yields fewer than 3 questions, the output is split by newlines instead.  
- **Output:** List of 5 questions fed into the interview loop  

### Agent 3 — Interviewer (Human-in-the-Loop)
- **Input:** Question list from Agent 2  
- **Task:** Present each question one at a time in a chat interface; collect and store the candidate's typed answers  
- **Output:** Full interview transcript (question + answer pairs)  

### Agent 4 — Evaluator
- **Input:** Full interview transcript + (optional) live web context  
- **Task:** Act as a strict Hiring Manager — evaluate answers, provide constructive feedback, and output a `SCORE: <number>` line  
- **Output:** Recruitment Probability Score (0–100%), a verdict badge (Strong Candidate / Needs Improvement / Not Ready), and detailed written feedback  

---

## 🔌 Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Frontend** | [Streamlit](https://streamlit.io) | Web UI, session state, chat interface |
| **LLM Inference** | [Ollama](https://ollama.com) | Local LLM server (GPU via WSL) |
| **Language Model** | [Llama 3.2](https://ai.meta.com/llama/) | Text generation for all agents |
| **LLM API Client** | `openai` SDK | OpenAI-compatible wrapper → Ollama |
| **Web Search** | [SearXNG](https://searxng.org) | Privacy-respecting self-hosted meta-search |
| **PDF Parsing** | [PyPDF2](https://pypi.org/project/PyPDF2/) | Extracts text from uploaded resume PDFs |
| **HTTP Client** | `requests` | SearXNG REST API calls |
| **Config** | `python-dotenv` | `.env` file for environment variables |
| **Legacy CLI** | [Google Gemini API](https://ai.google.dev/) | Used only in `main.py` (requires API key) |

---

## 🖥️ Prerequisites

Before first-time setup, ensure you have:

- **Windows 10/11** with **WSL 2** enabled (Ubuntu recommended)
- **NVIDIA GPU** with drivers installed (for GPU-accelerated Ollama in WSL)
- **[Docker Desktop](https://www.docker.com/products/docker-desktop/)** installed and running
- **Python 3.10+** installed on Windows
- At least **8 GB RAM** and **4 GB free disk space** for the Llama 3.2 model

---

## 🚀 First-Time Setup

### Step 1 — Install Ollama & Pull Model (WSL)

Open a **WSL terminal** and run:

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Start the Ollama server (keep this terminal open)
ollama serve

# Open a NEW WSL terminal tab and pull the model (~2 GB download)
ollama pull llama3.2

# Verify GPU is being used
nvidia-smi
```

> If `ollama serve` says `address already in use`, Ollama is already running — skip to the next step. ✅

---

### Step 2 — Start SearXNG via Docker (Windows PowerShell)

```powershell
# Pull and run SearXNG container
docker run -d --name searxng -p 8080:8080 searxng/searxng

# Enable the JSON output format (required for the API)
docker exec -it searxng sh -c "sed -i 's/- html/- html\n    - json/' /etc/searxng/settings.yml"

# Restart to apply the config change
docker restart searxng
```

Verify: open **http://localhost:8080** in your browser — you should see the SearXNG search page.

> **If you skip this step**, the app still works but without live web enrichment. The sidebar will show `● SearXNG Offline`.

---

### Step 3 — Set Up Python Environment (Windows PowerShell)

```powershell
cd "C:\Users\mohamed suhail\multi_agent_Resume_Reviewer"

# Create a virtual environment (first time only)
python -m venv venv

# Activate it
.\venv\Scripts\Activate

# Install all dependencies
pip install -r requirements.txt
```

---

### Step 4 — Configure Environment Variables

Copy `.env.example` to `.env`:

```powershell
copy .env.example .env
```

Edit `.env` if your SearXNG runs on a non-default port:

```env
SEARXNG_URL=http://localhost:8080

# Only needed for main.py (CLI / Gemini mode):
# GOOGLE_API_KEY=your_google_api_key_here
```

---

### Step 5 — Launch the App

```powershell
streamlit run app.py
```

Open **http://localhost:8501** in your browser. 🎉

---

## 🔄 Running the App (Every Session)

After your first-time setup, use these 3 commands each time you restart your PC:

```
WSL terminal:   ollama serve
PowerShell:     docker start searxng
PowerShell:     cd "C:\Users\mohamed suhail\multi_agent_Resume_Reviewer"
                .\venv\Scripts\Activate
                streamlit run app.py
```

---

## 📖 How to Use

1. **Upload your Resume** — click "Upload PDF" in the sidebar and select your resume file.
2. **Paste the Job Description** — copy the JD text into the sidebar text area.
3. **Check web search status** — the sidebar shows `● SearXNG Connected` (green) or `● SearXNG Offline` (red). Toggle "Enable live web search" as desired.
4. **Click "🔍 Analyze Resume"** — Agents 1 and 2 run automatically:
   - The Recruiter analysis appears on the main page.
   - 5 interview questions are prepared in the background.
5. **Complete the mock interview** — answer each question in the chat box. A progress bar tracks your position.
6. **Receive your score** — after question 5, Agent 4 grades your answers and displays:
   - Recruitment Probability Score (0–100%)
   - Verdict: ✅ Strong Candidate · ⚠️ Needs Improvement · ❌ Not Ready
   - Detailed written feedback
7. **Start over** — click "🔄 Start Over" in the sidebar to reset all state.

---

## ⚙️ Environment Variables

| Variable | Default | Description |
|---|---|---|
| `SEARXNG_URL` | `http://localhost:8080` | Base URL for the SearXNG instance |
| `GOOGLE_API_KEY` | *(none)* | Required only for the legacy `main.py` CLI script |
| `GEMINI_API_KEY` | *(none)* | Alias for `GOOGLE_API_KEY` (checked as fallback in `main.py`) |

---

## 📁 Project Structure

```
multi_agent_Resume_Reviewer/
├── app.py              # ★ Main Streamlit web app (Ollama + SearXNG)
├── web_search.py       # SearXNG integration module
├── main.py             # CLI script — legacy Gemini API version
├── requirements.txt    # Python dependencies
├── .env                # Environment variables (not committed to Git)
├── .env.example        # Template for environment variables
├── .gitignore          # Git ignore rules
├── LICENSE             # MIT License
├── resume.pdf          # Sample/test resume (not committed)
└── README.md           # This file
```

### Key Files

#### [`app.py`](app.py) — Streamlit Web Application
The primary entry point. Manages:
- Streamlit page config, custom CSS (Inter font, dark sidebar, hero banner)
- Session state for the full four-phase pipeline
- Sidebar: PDF upload, JD input, SearXNG toggle, action buttons
- Helper functions: `extract_pdf()`, `ask_llm()`, `fetch_web_context()`
- Four pipeline phases rendered sequentially on the main page

#### [`web_search.py`](web_search.py) — SearXNG Integration
Standalone module with four public functions:

| Function | Description |
|---|---|
| `search_web(query, num_results, categories)` | Queries SearXNG REST API; returns list of `{title, url, content}` dicts |
| `format_search_results(results)` | Formats result list into a prompt-ready text block |
| `search_and_format(query, num_results)` | Convenience wrapper: search + format in one call |
| `is_searxng_available()` | Health-checks the SearXNG instance; returns `bool` |

#### [`main.py`](main.py) — Legacy CLI Script
A terminal-based version of the same three-agent pipeline (Recruiter → Question Generator → Evaluator) using the **Google Gemini API** (`gemini-3-flash-preview`). Requires `GOOGLE_API_KEY` in `.env`. The interview loop uses `input()` instead of a chat UI.

---

## 🛠️ Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `model 'llama3.2' not found` | Model not pulled | Run `ollama pull llama3.2` in WSL |
| `Cannot connect to Ollama` | Ollama server not running | Run `ollama serve` in WSL |
| `address already in use` (Ollama) | Ollama already running | No action needed ✅ |
| `SearXNG Offline` badge in sidebar | Container not running | Run `docker start searxng` in PowerShell |
| `docker: command not found` | Docker Desktop not running | Open Docker Desktop app, wait for green icon |
| SearXNG `403 Forbidden` on JSON | JSON format not enabled | Re-run the `docker exec` sed command from Step 2 |
| `No text found in PDF` | Scanned / image-based PDF | Use a text-based (selectable text) PDF |
| Slow LLM responses | GPU not being used | Check `nvidia-smi` in WSL; ensure CUDA drivers are installed |
| `pipe not found` Docker error | Docker Desktop not started | Launch Docker Desktop from the Start Menu |
| Interview doesn't start | Fewer than 3 questions generated | Click "Start Over" and re-analyze — the model will retry parsing |

---

## 📝 License

This project is licensed under the [MIT License](LICENSE) © 2026 Mohamed Suhail.

---

## 🙏 Acknowledgements

- [Streamlit](https://streamlit.io/) — beautiful Python web framework
- [Ollama](https://ollama.com/) — making local LLMs accessible to everyone
- [Meta Llama 3.2](https://ai.meta.com/llama/) — the underlying language model
- [SearXNG](https://searxng.org/) — privacy-respecting open-source meta-search engine
- [Google Gemini](https://ai.google.dev/) — powering the legacy CLI version
