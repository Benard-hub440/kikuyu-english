import json


def load_dictionary(file_path):

    with open(file_path, "r", encoding="utf-8") as file:

        dictionary = json.load(file)

    return dictionary