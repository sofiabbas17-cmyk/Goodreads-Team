# importing packages and getting data ready
import ast, json, os, time
from pathlib import Path

import numpy as np
import pandas as pd


DATA_PATH = Path("../data/inappropriate_reviews_llm_labels_edit.csv")   # the team's latest CSV
ID_COL = "review_id"
TEXT_COL = "review_text"      # the ONLY column sent to Gemini
HAND_COL = "labels"           # hand labels: used for scoring only, never sent to Gemini
OUT_DIR = Path("llm_output")  # everything this notebook creates goes here
SAMPLE_SIZE = 50
SEED = 211
SLEEP_SECONDS = 6             # wait between calls to stay under the free tier's limit per minute


OUT_DIR.mkdir(exist_ok=True)

# Connect to Gemini (same as HW5). The key is read from .env and never printed.
import logging

from dotenv import load_dotenv, find_dotenv
from google import genai
from google.genai import errors, types

load_dotenv(find_dotenv(usecwd=True))
key = os.environ.get("GEMINI_API_KEY", "")
if not key or key.startswith("paste-"):
    raise ValueError("Add GEMINI_API_KEY to your .env file, then run this cell again.")

client = genai.Client(api_key=key)
GEMINI_MODEL = "gemini-3.5-flash-lite"  # use the replacement model if bCourses announces one

logging.getLogger("google_genai.types").setLevel(logging.ERROR)
print("Connected to Gemini.")

import sys
print(sys.executable)

# labels and definitions
LABEL_RULES = {
    "age-appropriateness": "The review says the book is not appropriate for children. Do NOT use it when the reviewer only says they themselves are too old for the book.",
    "religion": "Religion or spirituality is part of the complaint (use only when it is part of the complaint).",
    "racism": "The complaint is about race, racism (including so-called reverse racism), racist or ethnic stereotyping, or xenophobia.",
    "body-shaming": "The complaint is about body-shaming, body image, or fatphobia.",
    "bad-influence": "The book has a bad influence on kids, or teaches kids wrong or immoral behaviors and lessons.",
    "scary/dark": "The book is too scary, dark, disturbing, creepy, or described with similar words.",
    "illustrations": "The book's illustrations are part of the complaint (use only when illustrations are part of the complaint).",
    "abuse": "The complaint is about the book's portrayal of physical, psychological, or sexual abuse (the review explicitly mentions abuse).",
    "ableism": "The complaint is about the treatment of disabled people, including physical disabilities and developmental disabilities such as autism.",
    "non-factual": "The book's content gives incorrect information.",
    "sexism": "The complaint is about sexism, misogyny, patriarchy, or a negative or stereotypical portrayal of women and girls.",
    "classism": "The complaint is about classism, wealth superiority, or elitism.",
    "violence": "The complaint is about violence or any violent or harmful scenario.",
    "witchcraft": "Witchcraft is part of the complaint (use only when witchcraft is part of the complaint).",
    "crude-language": "The complaint is about crude, suggestive, sexual, or vulgar language, dialogue, or illustrations.",
    "drugs/alcohol": "The complaint is about the portrayal of drugs and/or alcohol in the book.",
    "preachy": "The complaint mentions the book being preachy.",
    "sexuality": "The complaint mentions sexuality, sexual orientation, or related words such as queer, gay, lesbian, homophobic, and homosexual.",
}
LABELS = list(LABEL_RULES)

EXTRA_RULES_V1 = [
    "Label by the topic of the complaint. Give EVERY label whose rule is met. Give none if no rule is met.",
    "Some complaints are inappropriate for audiences regardless of age (for example racist content). Do not add age-appropriateness for those unless the reviewer also says the book is not appropriate for children.",
    "bad-influence and drugs/alcohol are always about a young audience: whenever you give either one, also give age-appropriateness.",
    "Base the labels only on what the reviewer actually says. Do not infer a complaint that is not in the text.",
]


def build_system(rules, extra):
    lines = [
        "You are labeling one-star Goodreads reviews of children's books that were flagged as possibly complaining about inappropriateness.",
        "Decide which of the labels below apply to the review. A review can have several labels, one label, or none.",
        "",
        "Labels:",
    ]
    lines += [f"- {name}: {rule}" for name, rule in rules.items()]
    lines += ["", "Rules:"] + [f"- {r}" for r in extra]
    lines += ["", "Return llm_labels (a list of label names copied exactly as written above; an empty list if none apply) and llm_reasoning (one short sentence)."]
    return "\n".join(lines)


SYSTEM_V1 = build_system(LABEL_RULES, EXTRA_RULES_V1)


def build_schema(labels):
    """The reply format Gemini must follow."""
    return {
        "type": "object",
        "properties": {
            "llm_labels": {"type": "array", "items": {"type": "string", "enum": list(labels)}},
            "llm_reasoning": {"type": "string"},
        },
        "required": ["llm_labels", "llm_reasoning"],
    }


SCHEMA = build_schema(LABELS)   # if you add labels later, rebuild this from the new LABELS

import hashlib

def prompt_tag(system, schema):
    return hashlib.md5((system + json.dumps(schema, sort_keys=True)).encode()).hexdigest()[:6]

TAG1 = prompt_tag(SYSTEM_V1, SCHEMA)
V1_SAMPLE_PATH = OUT_DIR / f"llm_v1_sample50_{TAG1}.csv"

print(SYSTEM_V1)

# loading table and taking 50 review sample
# keep_default_na=False keeps empty cells as "" instead of NaN, so the table is written back exactly as it was read.
DATA_PATH = Path("../data/inappropriate_reviews_llm_labels_edit.csv")

data = pd.read_csv(DATA_PATH, dtype=str, keep_default_na=False)
ORIGINAL_COLUMNS = list(data.columns)

for col in (ID_COL, TEXT_COL, HAND_COL, "llm_labels", "llm_reasoning"):
    assert col in data.columns, f"Column {col!r} is missing. The columns are: {ORIGINAL_COLUMNS}"
assert data[ID_COL].is_unique, "review_id is not unique"
assert (data[TEXT_COL].str.strip() != "").all(), "Some reviews have no text"
print(data.shape, ORIGINAL_COLUMNS)

# What Gemini is allowed to see: ONLY the id and the review text. labels and notes are not in this table at all.
to_label = data[[ID_COL, TEXT_COL]].rename(columns={ID_COL: "id", TEXT_COL: "text"})

sample = to_label.sample(n=SAMPLE_SIZE, random_state=SEED)
print(len(to_label), "reviews in total;", len(sample), "in the sample")

# The hand labels ("['age-appropriateness', 'racism']" -> a set of label names). Used ONLY to score Gemini.
def parse_hand(cell):
    try:
        items = ast.literal_eval(cell)
        assert isinstance(items, (list, tuple))
    except (ValueError, SyntaxError, AssertionError):
        items = str(cell).replace("[", "").replace("]", "").replace("'", "").split(",")
    return {str(x).strip().lower() for x in items if str(x).strip()}


hand_sets = {rid: parse_hand(cell) for rid, cell in zip(data[ID_COL], data[HAND_COL])}

# Hand labels that Gemini has no definition for (it can never predict them):
extra_hand_labels = sorted({lab for s in hand_sets.values() for lab in s} - set(LABELS))
print("Hand labels not in LABELS:", extra_hand_labels or "none")

# Gemini round 1 labeling using v1 instruction
# Supplied (same as HW5, changed to many labels per review).
# Errors worth trying again, because they go away on their own: 429 = too many calls in one minute, 503 = server busy.
RETRY_CODES = {429, 503}


def ask_gemini(prompt, system, schema, max_tries=4):
    """Send one prompt with this system instruction and schema. Return the labels and the reasoning. Try again after a temporary error."""
    wait = 10  # seconds to wait before the first retry
    for attempt in range(1, max_tries + 1):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system,
                    response_mime_type="application/json",
                    response_schema=schema,
                ),
            )
            time.sleep(SLEEP_SECONDS)
            return json.loads(response.text)
        except errors.APIError as error:
            if error.code not in RETRY_CODES or attempt == max_tries:
                raise  # stop and show the error
            print(f"Error {error.code}. Waiting {wait} seconds, then trying again.")
            time.sleep(wait)
            wait = wait * 2  # wait longer each time: 10, 20, 40 seconds


def label_texts(texts, system, schema, path):
    """Ask Gemini about every review in texts (columns id and text only). Save each answer to path right away.
    Reviews that are already in the file are skipped, so you can run it again after an interruption."""
    done = (set(pd.read_csv(path, dtype={"id": str})["id"]) if path.exists() else set()) & set(texts["id"])
    for row in texts.itertuples():
        if row.id in done:
            continue
        reply = ask_gemini(f"Review: {row.text}", system, schema)
        labels = list(dict.fromkeys(lab for lab in reply.get("llm_labels", []) if lab in schema_labels(schema)))  # valid names, no repeats
        out = pd.DataFrame([{
            "id": row.id,
            "llm_labels": str(labels),                      # same format as the hand labels: "['a', 'b']", or "[]"
            "llm_reasoning": reply.get("llm_reasoning", ""),
            "model": GEMINI_MODEL,
        }])
        out.to_csv(path, mode="a", header=not path.exists(), index=False)
        done.add(row.id)
        print(len(done), "of", len(texts), "done")
    results = pd.read_csv(path, dtype=str, keep_default_na=False)
    return results[results["id"].isin(texts["id"])]


def schema_labels(schema):
    return schema["properties"]["llm_labels"]["items"]["enum"]

# Label the 50 with the v1 instruction (50 calls, a few minutes). If it stops, run this cell again: it skips the reviews already done.
v1_results = label_texts(sample, SYSTEM_V1, SCHEMA, V1_SAMPLE_PATH)

len(v1_results)    # Check: 50

def fill_columns(table, results, only_ids=None):
    """Return the team's table (same columns, same order) with llm_labels and llm_reasoning filled from results."""
    out = table[ORIGINAL_COLUMNS].copy()
    out["llm_labels"] = out[ID_COL].map(dict(zip(results["id"], results["llm_labels"]))).fillna("")
    out["llm_reasoning"] = out[ID_COL].map(dict(zip(results["id"], results["llm_reasoning"]))).fillna("")
    if only_ids is not None:
        out = out[out[ID_COL].isin(only_ids)]
    return out


v1_filled = fill_columns(data, v1_results, only_ids=sample["id"])
v1_filled.to_csv(OUT_DIR / "../data/inappropriate_reviews_llm_v1b_sample50.csv", index=False)
print("Saved the 50 sampled reviews with llm_labels and llm_reasoning filled in:", v1_filled.shape)
v1_filled[[ID_COL, HAND_COL, "llm_labels", "llm_reasoning"]].head()

# accuracy and disagreements
def to_set(cell):
    try:
        return {str(x) for x in ast.literal_eval(cell)} if str(cell).strip() else set()
    except (ValueError, SyntaxError):
        return set()


def evaluate(table, results):
    """Compare the hand labels in `table` with Gemini's labels in `results`. Returns one row per review, one row per label, and a summary."""
    t = table[[ID_COL, TEXT_COL, HAND_COL, "notes"]].merge(
        results[["id", "llm_labels", "llm_reasoning"]], left_on=ID_COL, right_on="id", how="inner")
    t["hand_set"] = [hand_sets[r] for r in t[ID_COL]]
    t["llm_set"] = t["llm_labels"].apply(to_set)
    t["exact_match"] = [h == g for h, g in zip(t["hand_set"], t["llm_set"])]
    t["missed_by_llm"] = [", ".join(sorted(h - g)) for h, g in zip(t["hand_set"], t["llm_set"])]     # false negatives
    t["extra_from_llm"] = [", ".join(sorted(g - h)) for h, g in zip(t["hand_set"], t["llm_set"])]    # false positives
    t["jaccard"] = [1.0 if not (h | g) else len(h & g) / len(h | g) for h, g in zip(t["hand_set"], t["llm_set"])]

    rows = []
    for lab in LABELS + extra_hand_labels:      # labels Gemini cannot know are included, so their misses are visible
        h = np.array([lab in s for s in t["hand_set"]])
        g = np.array([lab in s for s in t["llm_set"]])
        tp, fp, fn = int((h & g).sum()), int((~h & g).sum()), int((h & ~g).sum())
        rows.append({
            "label": lab, "hand_count": int(h.sum()), "llm_count": int(g.sum()),
            "true_pos": tp, "false_pos": fp, "false_neg": fn,
            "precision": tp / (tp + fp) if tp + fp else np.nan,
            "recall": tp / (tp + fn) if tp + fn else np.nan,
        })
    per_label = pd.DataFrame(rows).set_index("label")

    tp, fp, fn = per_label["true_pos"].sum(), per_label["false_pos"].sum(), per_label["false_neg"].sum()
    p = tp / (tp + fp) if tp + fp else np.nan
    r = tp / (tp + fn) if tp + fn else np.nan
    summary = {
        "n_reviews": len(t),
        "exact_match_accuracy": t["exact_match"].mean(),
        "average_overlap_jaccard": t["jaccard"].mean(),
        "micro_precision": p,
        "micro_recall": r,
        "micro_f1": 2 * p * r / (p + r) if p + r else np.nan,
    }
    return t, per_label, summary
v1_eval, v1_per_label, v1_summary = evaluate(data, v1_results)

print(pd.Series(v1_summary).round(3).to_string())
v1_per_label.round(2)

# The reviews where Gemini's labels are NOT exactly the hand labels. Read these as a group.
pd.set_option("display.max_colwidth", None)

v1_disagreements = v1_eval[~v1_eval["exact_match"]][
    [ID_COL, TEXT_COL, HAND_COL, "llm_labels", "missed_by_llm", "extra_from_llm", "llm_reasoning", "notes"]
]
v1_disagreements.to_csv(OUT_DIR / "../data/v1_disagreements.csv", index=False)   # share this file with the group
print(len(v1_disagreements), "of", len(v1_eval), "reviews differ")
v1_disagreements.head(1)

# editing definitions/rules for v2

LABEL_RULES_V2 = {
    "age-appropriateness": "Flag when the review explicitly talks about the book not being appropriate for children. Do not flag reviews that mention a reviewer being too old for a book, as that does not indicate inappropriateness in the context of our research question.",
    "religion": "Flag when the review mentions religion or spirituality as part of the complaint.",
    "racism": "Flag review when the complaint is about race, racism, racist/ethnic stereotyping, and xenophobia.",
    "body-shaming": "Flag review when the complaint is about body-shaming, body-image, and fatphobia.",
    "bad-influence": "Flag review if it explicitly talks about the book having a bad influence on children or teaching children wrong or immoral behaviors and lessons.",
    "scary/dark": "Flag review when the complaint explictly talks about a book being too scary, dark, disturbing, creepy.",
    "illustrations": "Flag review when a book's illustrations, pictures, photographs, images, or graphics are mentioned to be inappropriate, offensive, or not age-appropriate.",
    "abuse": "Flag review when the complaint is about a book's portrayal of physical, psychological, and/or sexual abuse.",
    "ableism": "Flag review when the complaint is about treatment of disabled people including physical disabilities and developmental disabilities like autism.",
    "non-factual": "Flag review when it mentions a book's content explicitly giving incorrect information.",
    "sexism": "Flag review when the complaint is about sexism, misogyny, patriarchy, or negative/stereotypical portrayal of women/girls. Flag if complaint mentions gender stereotyping.",
    "classism": "Flag review if the complaint is about classism, wealth superiority, and elitism.",
    "violence": "Flag review if the complaint is about violence or any violent/harmful scenario. The review should use the words 'violent', 'violence', or other synonymous words.",
    "witchcraft": "Flag review when witchcraft is part of the complaint.",
    "crude-language": "Flag review when the complaint is about the book having crude, suggestive, sexual, or vulgar writing/illustrations.",
    "drugs/alcohol": "Flag review when the complaint is about portrayal of drugs, alcohol, drug addicts, drug addiction, and alcoholics in the book.",
    "preachy": "Flag review when the complaint mentions the book being preachy.",
    "sexuality": "Flag review when the complaint mentions sexuality, sexual orientation, or other related words such as queer, gay, lesbian, homophobic, and homosexual.",
}
assert list(LABEL_RULES_V2) == LABELS, "V2 labels must match the V1 labels"


EXTRA_RULES_V2 = [
    "Label by the topic of the complaint. Give EVERY label whose definition is met by what the reviewer actually says. Give none if no definition is met.", 
     "Base the labels only on the reviewer's own words. Do not infer a complaint that is not in the text. A review that only says the book is bad, boring, or disappointing, or that dislikes the plot or characters, gets no labels.",
     "bad-influence and drugs/alcohol are always about a young audience: whenever you give either one, also give age-appropriateness. This applies even when the review also has a label from the audience-independent rule below.",
     "Some complaints are about the book's treatment of people or subjects, regardless of the audience's age: racism, ableism, and classism. For these, do not add age-appropriateness unless the reviewer also says the book is not appropriate for children/young audiences, or the bad-influence/drugs/alcohol rule above applies.",
     "If a complaint is about pictures, give illustrations plus the label for what is wrong with them (for example scary/dark or drugs/alcohol). Also give crude-language only when the pictures are suggestive, sexual, or vulgar.",
     "scary/dark does not automatically mean age-appropriateness. Give age-appropriateness with scary/dark only when the reviewer says the book is not appropriate or suitable for children or a young age group."
]

# Examples of further edits (delete the # to use):
# LABEL_RULES_V2["scary/dark"] = "The book is too scary, dark, disturbing or creepy, but NOT when the complaint is only about violent events (use violence for those)."
# EXTRA_RULES_V2.append("If a review fits both scary/dark and violence, give both.")

LABELS_V2 = list(LABEL_RULES_V2)
SYSTEM_V2 = build_system(LABEL_RULES_V2, EXTRA_RULES_V2)   
SCHEMA_V2 = build_schema(LABELS_V2)

TAG2 = prompt_tag(SYSTEM_V2, SCHEMA_V2)
V2_SAMPLE_PATH = OUT_DIR / f"llm_v2_sample50_{TAG2}.csv"
V2_ALL_PATH    = OUT_DIR / f"llm_all_v2_{TAG2}.csv"

print("v2 instruction differs from v1:", SYSTEM_V2 != SYSTEM_V1, "| labels:", len(LABELS_V2))

print(SYSTEM_V2)

# Optional: score v2 on the same 50. This number is too optimistic, because the definitions were polished
# after reading Gemini's mistakes on these same 50 reviews. Use it only to check that nothing got worse.
v2_results  = label_texts(sample,   SYSTEM_V2, SCHEMA_V2, V2_SAMPLE_PATH)
v2_eval, v2_per_label, v2_summary = evaluate(data, v2_results)

pd.DataFrame({"v1": v1_summary, "v2 (optimistic)": v2_summary}).round(3)

# label all reviews with finalized instructions
FINAL_SYSTEM, FINAL_SCHEMA = SYSTEM_V2, SCHEMA_V2     # the polished definitions
print(len(to_label), "reviews will be labeled, about", round(len(to_label) * (SLEEP_SECONDS + 1) / 60), "minutes")

all_results = label_texts(to_label, FINAL_SYSTEM, FINAL_SCHEMA, V2_ALL_PATH)
len(all_results)   # Check: the same as the number of reviews above

# Fill llm_labels and llm_reasoning into the team's table. Same columns, same order, nothing else changed.
final = fill_columns(data, all_results)
assert (final["llm_reasoning"] != "").all(), "Some reviews are not labeled yet: run the previous cell again."
assert list(final.columns) == ORIGINAL_COLUMNS
assert final[[ID_COL, "book_id", TEXT_COL, HAND_COL, "notes"]].equals(data[[ID_COL, "book_id", TEXT_COL, HAND_COL, "notes"]])

FINAL_CSV = OUT_DIR / f"inappropriate_reviews_llm_labels_filled_{TAG2}.csv"
final.to_csv(FINAL_CSV, index=False)
print("Saved", FINAL_CSV, final.shape)
final[[ID_COL, HAND_COL, "llm_labels", "llm_reasoning"]].head()

# A fair check of v2: the reviews that were NOT in the 50 used to polish the definitions.
held_out = data[~data[ID_COL].isin(sample["id"])]
ho_eval, ho_per_label, ho_summary = evaluate(held_out, all_results)

print(pd.Series(ho_summary).round(3).to_string())
ho_per_label.round(2)

n = len(final)
llm_counts = pd.Series([lab for cell in final["llm_labels"] for lab in sorted(to_set(cell))]).value_counts()
hand_counts = pd.Series([lab for s in hand_sets.values() for lab in s]).value_counts()

topic_table = pd.DataFrame({"llm_reviews": llm_counts, "hand_reviews": hand_counts}).fillna(0).astype(int)
topic_table["llm_share"] = (topic_table["llm_reviews"] / n).round(3)
topic_table["hand_share"] = (topic_table["hand_reviews"] / n).round(3)
topic_table = topic_table.sort_values("llm_reviews", ascending=False)
topic_table.index.name = "label"
topic_table.to_csv(OUT_DIR / "../data/topic_counts.csv")

print(n, "reviews;", sum(1 for c in final["llm_labels"] if not to_set(c)), "got no label from Gemini")
topic_table

# convert final round of llm labeling into csv file to use for visualizations
fourth_round_llm = final[[ID_COL, HAND_COL, "llm_labels", "llm_reasoning"]]

fourth_round_llm.to_csv("../data/fourth_round_llm.csv", index = False) 