import json
import sys
import os
from dotenv import load_dotenv

#This Loads the  environment variables from .env file
load_dotenv()

# This forces Python to look deeper for the AI library and check for all possible outcomes
try:
    import google.generativeai as genai
except (ImportError, AttributeError):
    try:
        from google import generativeai as genai
    except ImportError:
        # If all else fails,tell the user exactly what's wrong
        print("CRITICAL: AI library not found. Run: python -m pip install -U google-generativeai")
        raise
# Setting up the API Key to connect with the model
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# Use absolute path for dictionary
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DICT_PATH = os.path.join(BASE_DIR, "clean_dictionary.json")

# 2. Load your clean dictionary
with open(DICT_PATH, "r", encoding="utf-8") as file:
    KIKUYU_DICTIONARY = json.load(file)

def handle_chat_message(user_message):
    try:
        #Initializing   the model (Using gemini-flash-latest as it is confirmed to work with this key)
        model = genai.GenerativeModel('gemini-flash-latest')

        # 1.WORD EXTRACTION
        extraction_prompt = f"Extract ONLY the core Kikuyu word from: '{user_message}'. Reply with just the word. If no word is found, say 'NONE'."
        extraction_res = model.generate_content(extraction_prompt)
        extracted_word = extraction_res.text.strip().lower()

        # 2: LOOKUP 
        translation = KIKUYU_DICTIONARY.get(extracted_word, None)

        # PHASE 3: CONVERSATIONAL REPLY 
        response_prompt = f"""
        You are a friendly and helpful Kikuyu language assistant.
        The user said: "{user_message}"
        The word they are interested in is: "{extracted_word}"
        Our database translation is: "{translation}"

        Instructions:
        1. Reply naturally and warmly in English.
        2. If the translation is found, share it enthusiastically!
        3. If the translation is NOT found (None) or the word seems like nonsense ('NONE'), DO NOT just say "I don't know" or "It's not in the database."
        4. Instead, be encouraging. Say something like "That's an interesting one! I'm still building my Kikuyu library, so I haven't quite mastered that specific word yet. Is there anything else you'd like to explore together?"
        5. Keep the tone helpful, encouraging, and human-like.
        """
        final_res = model.generate_content(response_prompt)
        
        return final_res.text
    except Exception as e:
        error_msg = str(e)
        print(f"Error in handle_chat_message: {error_msg}")
        if "429" in error_msg or "quota" in error_msg.lower():
            return "I'm sorry, but I've reached my daily limit for AI responses. Please try again later or use the direct translator above."
        if "401" in error_msg or "API_KEY_INVALID" in error_msg:
            return "There's an issue with the AI configuration (API Key). Please check the setup."
        return "I'm having a little trouble thinking right now. Could you try asking that again?"