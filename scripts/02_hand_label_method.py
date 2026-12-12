# importing packages and getting data ready
import re
from collections import Counter
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS

import matplotlib.pyplot as plt
plt.style.use("Solarize_Light2")

data_clean = "../data/goodreads_onestar_clean.csv"   # cleaned data, one-star reviews only
TEXT_COL = "review_text"   # name of the column with the review text
MIN_WORDS = 10             # skip reviews shorter than this many words
SEED = 42 # random seed for reproducibility

HIDE = ["alice", "wonderland", "carroll", "silverstein", "peter"] # common titles and authors to hide

one_star = pd.read_csv(data_clean) # turning into a DataFrame
one_star = one_star.dropna(subset=[TEXT_COL]) # dropping reviews with no text
one_star = one_star[one_star[TEXT_COL].str.split().str.len() >= MIN_WORDS] # splitting review text into list of words, counting them, and keeping only reviews with at least MIN_WORDS words

print(f"1-star reviews: {len(one_star)}") # printing the number of 1-star reviews after filtering

# Pre-Analysis Code: Hand Labeling Method
from sklearn.preprocessing import MultiLabelBinarizer

df = pd.read_csv("../data/inappropriate_reviews_labels.csv") # reading in the hand-labeled reviews from the CSV file
df["labels"] = df["labels"].fillna("").str.split(";").apply(   # splitting the labels column into a list of labels for each review, including labels separated by semicolons, and filling in any missing values with an empty string
    lambda xs: [x.strip() for x in xs if x.strip()] # removing any stray spaces and empty strings from the list of labels
)
mlb = MultiLabelBinarizer()   
y = pd.DataFrame(mlb.fit_transform(df["labels"]), columns=mlb.classes_, index=df.index) # transforming the list of labels into a binary matrix of 0s and 1s, where each column corresponds to a label and each row corresponds to a review
df = df.join(y) # adding the label matrix to the original DataFrame, so that each review has a column for each label indicating whether it was flagged for that label or not

df["labels"] = df["labels"].apply(lambda xs: ["ableism" if x == "abelism" else x for x in xs]) # fixing typo in the labels column
df["labels"] = df["labels"].apply(lambda xs: ["age-appropriateness" if x == "age" else x for x in xs]) # changing "age" to "age-appropriateness" for a clearer label in the labels column

# filtering the dataframe to only include reviews that have been flagged as inappropriate, and selecting the relevant columns for further analysis
df_inappropriate =df[df["is_inappropriate_complaint"] == "yes"][["review_id", "book_id", "review_text", "labels", "notes"]] 
df_inappropriate.drop(df_inappropriate.index[0:3], inplace=True) # filtering out the first three rows which appear to be copy-pasted reviews

#####
# saving as a csv file for later LLM analysis
df_inappropriate_llm = df_inappropriate[["review_id", "book_id", "review_text", "labels","notes"]].copy()
df_inappropriate_llm["llm_labels"] = None
df_inappropriate_llm["llm_reasoning"] = None
df_inappropriate_llm.to_csv("../data/inappropriate_reviews_llm_labels.csv", index=False)
#####

# counting how many reviews have been flagged for each label, by exploding the list of labels into separate rows and counting how many times each label occurs
df_inappropriate["labels"].explode().value_counts() 

# reviews explicitly flagged for age-appropriateness versus not flagged for age-appropriateness
exploded = df_inappropriate["labels"].explode()
age_ids = exploded[exploded == "age-appropriateness"].index.unique()

df_inappropriate = df_inappropriate.copy()
df_inappropriate["has_age"] = df_inappropriate.index.isin(age_ids)

df_age_only = df_inappropriate[df_inappropriate["has_age"]]
df_not_age = df_inappropriate[~df_inappropriate["has_age"]]

print(df_inappropriate["has_age"].value_counts())

pct_of_age = round(df_inappropriate["has_age"].sum() / len(df_inappropriate) * 100, 1) # calculating the percentage of reviews that have been flagged for age-appropriateness

num_age = df_inappropriate["has_age"].sum()
num_total = len(df_inappropriate)
print(f"{num_age} of {num_total} reviews ({num_age / num_total * 100:.1f}%) are labeled age-appropriateness")

counts = df_inappropriate["labels"].explode().value_counts().head(10)
pct_of_reviews = (counts / len(df_inappropriate) * 100).round(1) # calculating the percentage of reviews that have been flagged for each label
print(pct_of_reviews)

# looking at the number of reviews for every label and the percentage of those reviews that have also been flagged as age-appropriateness, to see which labels are most often associated with age-appropriateness
label_column = df_inappropriate[["labels"]].copy() # copy of dataframe with only the labels column. double-brackets are used to keep it as a dataframe instead of a series, so that we can use the explode method on it
label_column["has_age"] = label_column["labels"].apply(lambda xs: "age-appropriateness" in xs) # checking if the list of labels for each review contains "age-appropriateness" and creating a new column called "has_age" that contains a boolean value indicating whether or not the review has been flagged as age-appropriateness
label_column = label_column.explode("labels").dropna(subset=["labels"]) # turning the list of labels for each review into separate rows, so that each row corresponds to a single label for a single review, and dropping any rows with missing values in the labels column
label_column = label_column[label_column["labels"] != "age-appropriateness"] # filtering out the age-appropriateness label from the dataframe, so that we can see how many reviews have been flagged for other labels in addition to age-appropriateness

result = (label_column.groupby("labels")["has_age"] # grouping the dataframe by label and counting how many reviews have been flagged as age-appropriateness for each label, and how many reviews have been flagged for each label in total
             .agg(n_reviews="size", also_age_appropriate="sum"))

result["pct"] = (result["also_age_appropriate"] / result["n_reviews"] * 100).round(1) # calculating the percentage of reviews that have been flagged as age-appropriateness for each label
result = result.sort_values("pct", ascending=False) # sorting results by descending percentage of reviews
print(result)

# filtering the dataframe to only include reviews that have been flagged as age-appropriateness, and creating a copy of the filtered dataframe to avoid modifying the original dataframe
df_age = df_inappropriate[df_inappropriate["labels"].apply(lambda xs: "age-appropriateness" in xs)].copy() 

n = len(df_age)
n # total number of reviews that have been flagged as age-appropriateness

others = (df_age["labels"].explode() # counting how many reviews have been flagged for each label
          .loc[lambda s: s != "age-appropriateness"] # filtering out the "age-appropriateness" label from the counts, so that we can see how many reviews have been flagged for other labels in addition to age-appropriateness
          .value_counts())
print(others)

pct_others_and_age = (others / n * 100).round(1) # calculating the percentage of age-appropriateness labeled reviews that have been flagged with another label
print(pct_others_and_age)

# exploratory tables

# table of most distinctive words in reviews that call something inappropriate
top = (
    distinct[~distinct["term"].str.contains("goodreads|https|www|http|susan|are|oz|lowry|rose")]
    .head(20)
    .copy()
)

table = pd.DataFrame({
    "Term": top["term"],
    "Score": top["score"].round(2),
    "Inappropriate reviews": top["count_A"],
    "% of inappropriate": (top["count_A"] / len(matched) * 100).round(1),
    "Other 1-star reviews": top["count_B"],
    "% of other": (top["count_B"] / len(others) * 100).round(1),
}).reset_index(drop=True)

table.index += 1

display_table = table.copy()
display_table.columns = [
    "Term",
    "Score",
    "Inappropriate\nreviews",
    "% of\ninappropriate",
    "Other 1-star\nreviews",
    "% of\nother",
]

fig, ax = plt.subplots(figsize=(8, 7))
ax.axis("off")
t = ax.table(cellText=display_table.values, colLabels=display_table.columns,
             loc="center", cellLoc="center")
t.auto_set_font_size(False)
t.set_fontsize(9)
t.auto_set_column_width(col=list(range(len(display_table.columns))))
t.scale(1, 1.8)

# make the header row stand out
for j in range(len(display_table.columns)):
    t[0, j].set_text_props(fontweight="bold")
    t[0, j].set_facecolor("#E8EEF7")

plt.savefig("distinctive_terms_table.png", dpi=200, bbox_inches="tight")
plt.show()

# table with relevant terms highlighted
n_flagged = int(has_trigger.sum())
n_other = int((~has_trigger).sum())
print(n_flagged, n_other, n_flagged + n_other == len(one_star))   # last value should be True

from matplotlib.patches import Patch

plot_df = table.copy()
plot_df["% flagged"] = plot_df["Inappropriate reviews"] / n_flagged * 100
plot_df["% other"] = plot_df["Other 1-star reviews"] / n_other * 100

cells = [
    [r["Term"], f'{r["Score"]:.2f}',
     f'{r["Inappropriate reviews"]:,}', f'{r["% flagged"]:.1f}%',
     f'{r["Other 1-star reviews"]:,}', f'{r["% other"]:.1f}%']
    for _, r in plot_df.iterrows()
]
headers = ["Term", "Score", "Flagged\nreviews", "% of\nflagged", "Other 1-star\nreviews", "% of\nother"]

AGE, RELIGION, CONTENT = "#FFE699", "#CFE2F3", "#F4CCCC"
HIGHLIGHT = {
    "old for": AGE, "too old": AGE,
    "bible": RELIGION, "christian": RELIGION, "god": RELIGION, "god's": RELIGION, "church": RELIGION,
    "political": CONTENT, "dark": CONTENT, "racism": CONTENT,
}

fig, ax = plt.subplots(figsize=(9, 9.5), facecolor="white")
fig.subplots_adjust(left=0.03, right=0.97, top=0.88, bottom=0.08)
ax.axis("off")

t = ax.table(cellText=cells, colLabels=headers, cellLoc="center",
             colWidths=[0.2, 0.12, 0.16, 0.14, 0.2, 0.14],
             bbox=[0, 0, 1, 1])
t.auto_set_font_size(False)
t.set_fontsize(10)

for (r, c), cell in t.get_celld().items():
    cell.set_edgecolor("white")
    cell.set_linewidth(1.5)
    if r == 0:
        cell.set_facecolor("#1F3A5F")
        cell.set_text_props(color="white", fontweight="bold")
    else:
        term = plot_df["Term"].iloc[r - 1]
        if term in HIGHLIGHT:
            cell.set_facecolor(HIGHLIGHT[term])
            cell.set_text_props(fontweight="bold")
        else:
            cell.set_facecolor("#F2F5FA" if r % 2 == 0 else "#FFFFFF")
        if c == 0:
            cell.set_text_props(fontweight="bold")

fig.suptitle("Words most distinctive of reviews calling a book inappropriate",
             x=0.03, y=0.97, ha="left", fontsize=14, fontweight="bold")
fig.text(0.03, 0.925, "1-star reviews of children's books",
         ha="left", fontsize=10, color="gray")

fig.legend(handles=[Patch(facecolor=AGE, label="Age"),
                    Patch(facecolor=RELIGION, label="Religion"),
                    Patch(facecolor=CONTENT, label="Other content themes")],
           loc="lower center", ncol=3, frameon=False, fontsize=9)

plt.savefig("distinctive_terms_table.png", dpi=200, facecolor="white")
plt.show()

fig.savefig("tf-idf_words.png", dpi=300, bbox_inches="tight") # saving figure as .png