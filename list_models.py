import google.generativeai as genai

# Setup the API Key
genai.configure(api_key="YOUR API KEY")

print("Listing models...")
try:
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            print(m.name)
except Exception as e:
    print(f"Error: {e}")
