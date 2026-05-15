import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

RESUME_CHAR_LIMIT = 2000  # chars per resume in batch prompt; keeps total under ~6000 tokens

GROQ_MODEL = "llama-3.3-70b-versatile"
GROQ_FALLBACK_MODELS = []
GEMINI_MODEL = "gemini-2.5-flash"

MIN_RESUMES = 2
MAX_RESUMES = 10

APP_TITLE = "Resume Shortlister"
APP_ICON = "📋"
