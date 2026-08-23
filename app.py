import difflib
import os

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from starlette.requests import Request

from chatbot_helper import handle_chat_message
from dictionary_loader import load_dictionary


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DICT_PATH = os.path.join(BASE_DIR, "clean_dictionary.json")

app = FastAPI(title="Kikuyu-English Translator")
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
dictionary = load_dictionary(DICT_PATH)


class TranslationRequest(BaseModel):
    word: str = ""


class ChatRequest(BaseModel):
    message: str = ""


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.post("/translate")
def translate(payload: TranslationRequest):
    translated_words = []

    for word in payload.word.lower().split():
        if word in dictionary:
            translated_words.append(dictionary[word])
            continue

        possible_matches = difflib.get_close_matches(word, dictionary.keys(), n=1, cutoff=0.6)
        translated_words.append(dictionary[possible_matches[0]] if possible_matches else "[unknown]")

    return {"translation": " ".join(translated_words)}


@app.post("/chat")
def chat(payload: ChatRequest):
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="I didn't catch that. Try again?")

    return {"response": handle_chat_message(payload.message)}


if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=5001, reload=True)
