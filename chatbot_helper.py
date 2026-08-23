import json
import os
import re

import requests

from ollama import generate


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DICT_PATH = os.path.join(BASE_DIR, "clean_dictionary.json")

with open(DICT_PATH, "r", encoding="utf-8") as file:
    KIKUYU_DICTIONARY = json.load(file)


def _extract_word(user_message):
    response = generate(
        f"User message: {user_message!r}",
        system=(
            "Extract the one Kikuyu word the user wants help with. "
            "Return only that word in lowercase, without punctuation or explanation. "
            "If there is no Kikuyu word to extract, return NONE."
        ),
    ).lower()
    match = re.search(r"[a-z\u00c0-\u024f']+", response)
    return match.group(0) if match else "none"


def handle_chat_message(user_message):
    """Answer using the local Qwen model and the project dictionary."""
    try:
        extracted_word = _extract_word(user_message)
        translation = KIKUYU_DICTIONARY.get(extracted_word)

        if translation:
            context = f'The dictionary translates "{extracted_word}" as "{translation}".'
        else:
            context = "The requested word was not found in the local Kikuyu dictionary."

        return generate(
            f"User message: {user_message!r}\n{context}",
            system=(
                "You are a friendly Kikuyu language assistant. Reply warmly and concisely in English. "
                "Use the supplied dictionary result as the source of truth. When a word is not found, "
                "say you are still building the local Kikuyu library and invite the user to try another word."
            ),
        )
    except requests.RequestException as error:
        print(f"Ollama request failed: {error}")
        return (
            "I can't reach the local Qwen assistant. Start Ollama with `ollama serve` "
            "and make sure the configured model is installed."
        )
    except (KeyError, ValueError) as error:
        print(f"Unexpected Ollama response: {error}")
        return "The local Qwen assistant returned an unexpected response. Please try again."
