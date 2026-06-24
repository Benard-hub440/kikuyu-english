import os
from flask import Flask, render_template, request, jsonify
from dictionary_loader import load_dictionary
from chatbot_helper import handle_chat_message  #  Importing AI logic
import difflib

app = Flask(__name__)

# Load the Dictionary from its absolute path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DICT_PATH = os.path.join(BASE_DIR, "clean_dictionary.json")
dictionary = load_dictionary(DICT_PATH)

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/translate", methods=["POST"])
def translate():
    data = request.get_json()
    sentence = data.get("word", "").lower()
    words = sentence.split()
    translated_words = []

    for word in words:
        if word in dictionary:
            translated_words.append(dictionary[word])
        else:
            possible_matches = difflib.get_close_matches(
                word, dictionary.keys(), n=1, cutoff=0.6
            )
            if possible_matches:
                closest_word = possible_matches[0]
                translated_words.append(dictionary[closest_word])
            else:
                translated_words.append("[unknown]")

    final_translation = " ".join(translated_words)
    return jsonify({"translation": final_translation})

#   The new AI CHATBOT ROUTE (Incorporating the Agent)

@app.route("/chat", methods=["POST"])
def chat():
    # Get JSON data from frontend 
    data = request.get_json()
    user_message = data.get("message", "")

    if not user_message:
        return jsonify({"response": "I didn't catch that. Try again?"}), 400

    # Call the AI logic from our helper file
    # This function extracts the word and talks to Gemini
    bot_reply = handle_chat_message(user_message)

    return jsonify({
        "response": bot_reply
    })

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5001, debug=True)