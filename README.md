# 🎯 TalentTune-Lite

A **multi-agent AI Resume Screening & Mock Interview** system — available as a **Streamlit web app** (fully local via Ollama) and a **CLI script** (via Google Gemini API).

**Built with:** Streamlit · Ollama · Llama 3.2 · Google Gemini · PyPDF2

---

## ✨ Features

| Agent | Role |
|---|---|
| **🔍 Recruiter** | Analyzes your resume against the Job Description — highlights strengths, gaps & recommendations |
| **❓ Question Generator** | Auto-generates 5 targeted technical questions based on your skill gaps |
| **💬 Interviewer** | Interactive mock interview, one question at a time (web UI only) |
| **📊 Evaluator** | Grades your answers and provides a **Recruitment Probability Score** out of 100% |

### Two Modes

| Mode | File | LLM Backend | Interface |
|---|---|---|---|
| 🌐 **Web App** | `app.py` | Ollama (Llama 3.2) — fully local, no API keys | Streamlit browser UI |
| 💻 **CLI** | `main.py` | Google Gemini API — requires API key | Terminal |

---

## 🚀 Quick Start

### Prerequisites

| Requirement | Install Guide |
|---|---|
| **Python 3.8+** | [python.org](https://www.python.org/downloads/) |
| **Ollama** (for web app) | [ollama.com/download](https://ollama.com/download) |
| **Llama 3.2 model** (for web app) | `ollama pull llama3.2` |
| **Google API Key** (for CLI only) | [aistudio.google.com](https://aistudio.google.com/app/apikey) |

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/SUHAIL-1010/TalentTune-Lite.git
cd TalentTune-Lite

# 2. (Recommended) Create a virtual environment
python -m venv venv
source venv/bin/activate   # Linux/Mac
venv\Scripts\activate      # Windows

# 3. Install dependencies
pip install -r requirements.txt
```

### ▶️ Option A — Run the Web App (Fully Local)

```bash
# Make sure Ollama is running with the model pulled
ollama serve               # Start the Ollama server (if not already running)
ollama pull llama3.2       # Download the model (one-time step)

# Launch the app
streamlit run app.py
```

Open **http://localhost:8501** in your browser.

### ▶️ Option B — Run the CLI Script (Google Gemini)

```bash
# 1. Create a .env file from the example
cp .env.example .env       # Linux/Mac
copy .env.example .env     # Windows

# 2. Add your Google API key to .env
#    Edit .env and replace "your_google_api_key_here" with your actual key

# 3. Place your resume as resume.pdf in the project folder

# 4. Run
python main.py
```

---

## 📖 How to Use

### Web App (`app.py`)

1. **Upload your Resume** (PDF) in the sidebar
2. **Paste the Job Description** in the sidebar text area
3. Click **"🔍 Analyze Resume"**
4. Review the AI's strengths & gaps analysis
5. Answer the **5 mock interview questions** one by one in the chat
6. Receive your **Recruitment Probability Score** and detailed feedback

### CLI (`main.py`)

1. Place your `resume.pdf` in the project root
2. Run `python main.py`
3. The recruiter agent analyzes your resume against a built-in job description
4. Answer the **5 generated interview questions** in the terminal
5. Receive your evaluation and recruitment probability score

---

## 📁 Project Structure

```
TalentTune-Lite/
├── app.py                # Streamlit web app (Ollama + Llama 3.2)
├── main.py               # CLI script (Google Gemini API)
├── requirements.txt      # Python dependencies
├── .env.example          # Template for environment variables
├── .gitignore            # Files excluded from Git
├── LICENSE               # MIT License
└── README.md             # This file
```

---

## 🔌 Tech Stack

| Component | Web App (`app.py`) | CLI (`main.py`) |
|---|---|---|
| **Frontend** | Streamlit | Terminal |
| **LLM Backend** | Ollama (local) | Google Gemini (cloud) |
| **Model** | Llama 3.2 | gemini-3-flash-preview |
| **PDF Parsing** | PyPDF2 | PyPDF2 |
| **API Layer** | OpenAI SDK → Ollama | google-genai SDK |

> **Web App:** No cloud API keys required. Communicates with your local Ollama server at `http://localhost:11434`.
>
> **CLI:** Requires a `GOOGLE_API_KEY` in `.env`. Get one free at [aistudio.google.com](https://aistudio.google.com/app/apikey).

---

## 🛠️ Troubleshooting

| Issue | Solution |
|---|---|
| *Cannot connect to Ollama* | Run `ollama serve` in a separate terminal |
| *Model not found* | Run `ollama pull llama3.2` |
| *No text extracted from PDF* | Ensure the PDF contains selectable text (not scanned images) |
| *Slow responses* | Llama 3.2 performance depends on your hardware (GPU recommended) |
| *API Key not found (CLI)* | Create `.env` from `.env.example` and add your Google API key |

---

## 📝 License

This project is licensed under the [MIT License](LICENSE).

---

## 🙏 Acknowledgements

- [Streamlit](https://streamlit.io/) — for the beautiful web framework
- [Ollama](https://ollama.com/) — for making local LLMs accessible
- [Meta Llama 3.2](https://ai.meta.com/llama/) — the underlying language model
- [Google Gemini](https://ai.google.dev/) — cloud LLM for CLI mode
