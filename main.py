import os
import PyPDF2
from dotenv import load_dotenv
from google import genai

# 1. Load API Key
load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")

if api_key:
    os.environ["GEMINI_API_KEY"] = api_key
else:
    raise ValueError("API Key not found. Please set GOOGLE_API_KEY in your .env file.")

client = genai.Client()

# 2. Extract Text from PDF
def extract_text_from_pdf(pdf_path):
    text = ""
    try:
        with open(pdf_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            for page in reader.pages:
                text += page.extract_text() + "\n"
        return text
    except FileNotFoundError:
        return "Resume not found. Please ensure 'resume.pdf' is in the folder."

resume_text = extract_text_from_pdf("resume.pdf")

job_description = """
Looking for a GenAI Intern. 
Must have: Basic Python, Machine Learning concepts, knowledge of Prompt Engineering, 
RAG (Retrieval-Augmented Generation), and exposure to Multi-Agent frameworks like LangChain or CrewAI.
"""

# ---------------------------------------------------------
# AGENT 1: THE RECRUITER
# ---------------------------------------------------------
print("🤖 Agent 1 (Recruiter) is analyzing your resume against the JD...\n")
recruiter_prompt = f"Analyze this resume: {resume_text}\nAgainst this JD: {job_description}\nList strengths and missing skills."

recruiter_analysis = client.models.generate_content(
    model="gemini-3-flash-preview", 
    contents=recruiter_prompt
).text

# ---------------------------------------------------------
# AGENT 2: QUESTION GENERATOR
# ---------------------------------------------------------
print("🤖 Agent 2 (Interviewer) is generating your personalized questions...\n")

# We ask the AI to separate questions with ||| so Python can split them easily
question_prompt = f"""
Based on this recruiter analysis: {recruiter_analysis}
Generate exactly 5 tough technical interview questions targeting the candidate's missing skills.
CRITICAL INSTRUCTION: Separate each question using exactly the characters "|||". Do not use numbers, bullet points, or newlines between questions.
Example: Question 1 text|||Question 2 text|||Question 3 text
"""

questions_response = client.models.generate_content(
    model="gemini-3-flash-preview", 
    contents=question_prompt
).text

# Parse the questions into a Python list
questions_list = [q.strip() for q in questions_response.split('|||') if q.strip()]

# ---------------------------------------------------------
# INTERACTIVE LOOP (HUMAN-IN-THE-LOOP)
# ---------------------------------------------------------
print("="*50)
print("🚀 MOCK INTERVIEW STARTING!")
print("Type your answer and press Enter. The AI will evaluate you at the end.")
print("="*50 + "\n")

interview_transcript = ""

# Ask max 5 questions, one by one
for i, question in enumerate(questions_list[:5]):
    print(f"🔹 Q{i+1}: {question}")
    user_answer = input("💬 Your Answer: ")
    print("-" * 50)
    
    # Save the Q&A history
    interview_transcript += f"Question {i+1}: {question}\nCandidate Answer: {user_answer}\n\n"

# ---------------------------------------------------------
# AGENT 3: THE EVALUATOR
# ---------------------------------------------------------
print("🤖 Agent 3 (Evaluator) is grading your responses...\n")

eval_prompt = f"""
You are the Hiring Manager for the GenAI Core Team at Tata Elxsi.
Review this candidate's live interview transcript:

{interview_transcript}

Provide the following:
1. Constructive feedback on their answers (what was good, what was wrong).
2. A final 'Recruitment Probability Score' as a percentage (e.g., 85%).
Be strict but fair.
"""

eval_response = client.models.generate_content(
    model="gemini-3-flash-preview", 
    contents=eval_prompt
).text

print("="*50)
print("🎯 FINAL RECRUITMENT DECISION")
print("="*50)
print(eval_response)
