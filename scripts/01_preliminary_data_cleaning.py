import pandas as pd
import json 

chunks = pd.read_json('goodreads_reviews_children.json', lines=True, chunksize=100_000)
df = pd.concat(chunk for chunk in chunks)
df.groupby('rating').size()
df_onestar = df[df['rating'] == 1]
df_onestar.to_csv("../data/goodreads_onestar.csv", index=False)

df = pd.read_csv('../data/goodreads_onestar.csv')
df_clean = df.dropna(subset=["review_text"]) 

from langdetect import detect, DetectorFactory
DetectorFactory.seed = 0

def safe_detect(t):
    try: return detect(t)
    except: return "unknown"

df_clean["lang"] = df_clean["review_text"].map(safe_detect)
df_clean = df_clean[df_clean["lang"] == "en"]
df_clean = df_clean.drop_duplicates(subset=["user_id", "review_text"])
df_clean.to_csv("../data/goodreads_onestar_clean.csv", index=False)

