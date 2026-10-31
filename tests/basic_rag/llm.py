import os
from dotenv import load_dotenv
from llama_index.llms.gemini import Gemini

load_dotenv()


def get_llm():
    api_key = os.getenv("GEMINI_API_KEY")

    return Gemini(model="models/gemini-2.5-flash", api_key=api_key, temperature=0.1)
