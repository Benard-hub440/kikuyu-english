import json
import sys
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# This forces Python to look deeper for the AI library
try:
    import google.generativeai as genai
except (ImportError, AttributeError):
    try:
        from google import generativeai as genai
    except ImportError:
        # If all else fails, we tell the user exactly what's wrong
        print("CRITICAL: AI library not found. Run: python -m pip install -U google-generativeai")
        raise
# 1. Setup the API Key
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# 2. Load your clean dictionary
with open("clean_dictionary.json", "r", encoding="utf-8") as file:
    KIKUYU_DICTIONARY = json.load(file)

def handle_chat_message(user_message):
    try:
        # Initialize the model (Gemini 2.0 Flash is available)
        model = genai.GenerativeModel('gemini-2.0-flash')

        # --- PHASE 1: WORD EXTRACTION ---
        extraction_prompt = f"Extract ONLY the core Kikuyu word from: '{user_message}'. Reply with just the word."
        extraction_res = model.generate_content(extraction_prompt)
        extracted_word = extraction_res.text.strip().lower()

        # --- PHASE 2: LOOKUP ---
        translation = KIKUYU_DICTIONARY.get(extracted_word, None)

        # --- PHASE 3: CONVERSATIONAL REPLY ---
        response_prompt = f"""
        The user said: "{user_message}"
        The word is: "{extracted_word}"
        The database translation is: "{translation}"
        Reply naturally. If translation is None, say you don't know it yet.
        """
        final_res = model.generate_content(response_prompt)
        
        return final_res.text
    except Exception as e:
        print(f"Error in handle_chat_message: {e}")
        if "429" in str(e) or "quota" in str(e).lower():
            return "I'm sorry, but I've reached my daily limit for AI responses. Please try again later or use the direct translator above."
        return "I'm having a little trouble thinking right now. Could you try asking that again?"