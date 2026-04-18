import google.generativeai as genai

# Paste your API key here
genai.configure(api_key="APIKEY")

print("Models available to your API key:")
for m in genai.list_models():
    if 'generateContent' in m.supported_generation_methods:
        print(m.name)