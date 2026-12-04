import hashlib
import json
import os
import re
from threading import Lock

import httpx
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama, OllamaEmbeddings
from ollama import ResponseError as OllamaResponseError

load_dotenv()

MODEL = os.getenv("OLLAMA_MODEL", "MODEL_OF_CHOICE")
EMBEDDING_MODEL = os.getenv("OLLAMA_EMBEDDING_MODEL", "EMBEDING_MODEL_CHOICE")
HOST_URL = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DICT_PATH = os.path.join(BASE_DIR, "clean_dictionary.json")
INDEX_DIR = os.path.join(BASE_DIR, ".chroma")
INDEX_MANIFEST_PATH = os.path.join(INDEX_DIR, "dictionary.sha256")
COLLECTION_NAME = "kikuyu_dictionary"
RELEVANCE_THRESHOLD = 0.3
MAX_RESULTS = 4
COMMON_ENGLISH_WORDS = {
    "a", "am", "an", "are", "as", "at", "be", "by", "do", "he", "i", "if",
    "in", "is", "it", "me", "my", "no", "of", "on", "or", "so", "to", "up",
    "us", "we",
}

_vector_store = None
_indexed_fingerprint = None
_index_lock = Lock()

CHAT_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a friendly Kikuyu-English translation assistant. "
            "Use only the supplied dictionary entries as evidence for translations. "
            "Do not invent or guess dictionary meanings. If the entries do not answer "
            "the question, say that the local dictionary has no relevant entry and ask "
            "the user to try a specific Kikuyu word. Reply concisely in English.",
        ),
        (
            "human",
            "User question:\n{question}\n\n"
            "Retrieved dictionary entries:\n{context}",
        ),
    ]
)


def _load_dictionary():
    with open(DICT_PATH, "r", encoding="utf-8") as file:
        dictionary = json.load(file)

    if not isinstance(dictionary, dict) or not all(
        isinstance(word, str) and isinstance(meaning, str)
        for word, meaning in dictionary.items()
    ):
        raise ValueError("The Kikuyu dictionary must contain word-to-meaning strings")

    return dictionary


def _index_fingerprint(dictionary):
    serialized = json.dumps(
        {"dictionary": dictionary, "embedding_model": EMBEDDING_MODEL},
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _dictionary_documents(dictionary):
    return [
        Document(
            page_content=f"Kikuyu word: {word}\nEnglish meaning: {meaning}",
            metadata={"word": word, "meaning": meaning},
        )
        for word, meaning in dictionary.items()
    ]


def _get_vector_store():
    global _vector_store, _indexed_fingerprint

    with _index_lock:
        dictionary = _load_dictionary()
        fingerprint = _index_fingerprint(dictionary)
        if _vector_store is not None and _indexed_fingerprint == fingerprint:
            return _vector_store, dictionary

        embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL, base_url=HOST_URL)
        if os.path.isfile(INDEX_MANIFEST_PATH):
            with open(INDEX_MANIFEST_PATH, "r", encoding="utf-8") as file:
                indexed_fingerprint = file.read().strip()
            if indexed_fingerprint == fingerprint:
                vector_store = Chroma(
                    collection_name=COLLECTION_NAME,
                    embedding_function=embeddings,
                    persist_directory=INDEX_DIR,
                )
                stored_metadata = vector_store.get(include=["metadatas"])["metadatas"]
                stored_words = {
                    metadata.get("word")
                    for metadata in stored_metadata
                    if metadata is not None
                }
                if stored_words == set(dictionary):
                    _vector_store = vector_store
                    _indexed_fingerprint = fingerprint
                    return _vector_store, dictionary

        if os.path.isdir(INDEX_DIR):
            previous_store = Chroma(
                collection_name=COLLECTION_NAME,
                embedding_function=embeddings,
                persist_directory=INDEX_DIR,
            )
            previous_store.delete_collection()

        if not dictionary:
            raise ValueError("The Kikuyu dictionary contains no entries")

        _vector_store = Chroma.from_documents(
            documents=_dictionary_documents(dictionary),
            embedding=embeddings,
            collection_name=COLLECTION_NAME,
            persist_directory=INDEX_DIR,
        )
        with open(INDEX_MANIFEST_PATH, "w", encoding="utf-8") as file:
            file.write(fingerprint)
        _indexed_fingerprint = fingerprint
        return _vector_store, dictionary


def _retrieve_entries(question, vector_store, dictionary):
    tokens = re.findall(r"[^\W_]+(?:['’][^\W_]+)*", question.casefold())
    quoted_words = {
        word
        for phrase in re.findall(
            r"""["“‘]([^\s'"“”‘’]+)["”’]""", question.casefold()
        )
        for word in re.findall(r"[^\W_]+(?:['’][^\W_]+)*", phrase)
    }
    matched_words = []
    for token in tokens:
        if (
            token in dictionary
            and (token not in COMMON_ENGLISH_WORDS or token in quoted_words)
            and token not in matched_words
        ):
            matched_words.append(token)

    entries = [
        Document(
            page_content=f"Kikuyu word: {word}\nEnglish meaning: {dictionary[word]}",
            metadata={"word": word, "meaning": dictionary[word]},
        )
        for word in matched_words
    ]
    seen_words = set(matched_words)

    for document, score in vector_store.similarity_search_with_relevance_scores(
        question, k=MAX_RESULTS
    ):
        word = document.metadata.get("word")
        if score >= RELEVANCE_THRESHOLD and word not in seen_words:
            entries.append(document)
            seen_words.add(word)
    return entries[:MAX_RESULTS]


def handle_chat_message(user_message):
    """Answer a question using retrieved entries from the local Kikuyu dictionary."""
    try:
        vector_store, dictionary = _get_vector_store()
        entries = _retrieve_entries(user_message, vector_store, dictionary)
        if not entries:
            return (
                "I couldn't find a relevant entry in the local Kikuyu dictionary. "
                "Please try asking about a specific Kikuyu word."
            )

        context = "\n\n".join(document.page_content for document in entries)
        chain = CHAT_PROMPT | ChatOllama(
            model=MODEL,
            base_url=HOST_URL,
            temperature=0,
        )
        response = chain.invoke({"question": user_message, "context": context})
        content = response.content
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Ollama returned an empty or invalid response")
        return content.strip()
    except (httpx.HTTPError, OllamaResponseError) as error:
        print(f"Ollama request failed: {error}")
        return (
            "I can't reach the local Ollama service. Start it with `ollama serve` "
            "and make sure both configured models are installed."
        )
    except (KeyError, ValueError) as error:
        print(f"Unexpected chat or dictionary response: {error}")
        return "The local Kikuyu assistant returned an unexpected response. Please try again."
