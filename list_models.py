"""List the models available from the local Ollama service."""

import requests

from ollama import OLLAMA_HOST


def main():
    try:
        response = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=10)
        response.raise_for_status()
        for model in response.json().get("models", []):
            print(model["name"])
    except requests.RequestException as error:
        print(f"Could not reach Ollama at {OLLAMA_HOST}: {error}")


if __name__ == "__main__":
    main()
