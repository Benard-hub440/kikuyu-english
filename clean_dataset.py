import json

clean_dictionary = {}

with open("data.jsonl", "r", encoding="utf-8") as file:

    for line in file:

        data = json.loads(line)

        word = str(
            data.get("word", "")
        ).strip().lower()

        senses = data.get("senses", [])

        if word and senses:

            glosses = senses[0].get("glosses", [])

            if glosses:

                meaning = str(
                    glosses[0]
                ).strip()

                # Keep only short meanings
                if len(meaning.split()) <= 4:

                    clean_dictionary[word] = meaning

# Save clean dictionary
with open(
    "clean_dictionary.json",
    "w",
    encoding="utf-8"
) as output:

    json.dump(
        clean_dictionary,
        output,
        ensure_ascii=False,
        indent=4
    )

print("Clean dataset created successfully!")
print("Total clean words:", len(clean_dictionary))