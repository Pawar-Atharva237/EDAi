import pandas as pd
from deep_translator import GoogleTranslator

translator = GoogleTranslator(source='auto', target='hi')

def translate_long(text):
    text = str(text)
    
    # split text into chunks of 4000 characters
    chunks = [text[i:i+4000] for i in range(0, len(text), 4000)]
    
    translated_chunks = []
    for chunk in chunks:
        translated_chunks.append(translator.translate(chunk))
    
    return " ".join(translated_chunks)


df = pd.read_csv("Fake.csv")

subset = df.iloc[22115:22165].copy()

subset['title'] = subset['title'].apply(translate_long)
subset['text'] = subset['text'].apply(translate_long)
subset['subject'] = subset['subject'].apply(translate_long)

subset.to_csv("translated_hindi_news.csv", index=False, encoding="utf-8")

print("Translation completed")