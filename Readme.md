# Kikuyu-English Translator

A web application for translating Kikuyu words into English. The app uses FastAPI for its API and serves a browser interface with a direct dictionary lookup and a chat assistant.

## How chat works

The chat assistant uses retrieval-augmented generation (RAG) over `clean_dictionary.json`, which maps Kikuyu words to English meanings:

1. The browser sends the user's question as JSON to `POST /chat`.
2. LangChain embeds the question locally with Ollama's `nomic-embed-text` model and retrieves relevant dictionary entries from Chroma.
3. If the user included an exact dictionary word, that entry is included directly alongside semantic search results.
4. LangChain passes the question and retrieved entries to Ollama's `qwen2.5:1.5b` model to produce a concise, dictionary-grounded answer.
5. FastAPI returns the answer as `{"response": "..."}`. If there are no relevant entries, the assistant asks the user to try a specific Kikuyu word instead of guessing.

The chat endpoint retains the existing JSON contract: send `{"message": "..."}` and receive `{"response": "..."}`. The separate `POST /translate` endpoint continues to use direct dictionary lookup.

## Requirements

- Python 3.10+
- [Ollama](https://ollama.com/) installed and running locally
- The `qwen2.5:1.5b` generation model and `nomic-embed-text` embedding model

## Setup

Create and activate a virtual environment, then install the project dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

In another terminal, start Ollama and download both required models:

```bash
ollama serve
ollama pull qwen2.5:1.5b
ollama pull nomic-embed-text
```

Optionally configure the local Ollama endpoint and model names in a `.env` file:

```dotenv
OLLAMA_HOST=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5:1.5b
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
```

Start the web application:

```bash
python app.py
```

Open [http://127.0.0.1:5001](http://127.0.0.1:5001).

## Dictionary index

The RAG index is built from `clean_dictionary.json` the first time a chat request needs it and stored locally in `.chroma/`. The helper fingerprints the dictionary and rebuilds the Chroma collection automatically when the JSON data changes. The generated index is local application data and is excluded from Git.

## Project structure

```text
app.py                  FastAPI app and API routes
chatbot_helper.py       LangChain retrieval and Ollama answer generation
clean_dictionary.json   Kikuyu-word to English-meaning data used by the app
dictionary_loader.py    JSON dictionary loader for direct translation
requirements.txt        Python dependencies
static/                 CSS
templates/              Browser interface
```
