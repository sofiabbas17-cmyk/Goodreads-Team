---
layout: default
title: "GoodReads Data"
---

<!--
This website is public. Do not include private data, credentials, identifying
information, or material that you do not have permission to share.
-->

<img width="1200" height="628" alt="1_1An64QITH2du6dsmZQZQxg" src="https://github.com/user-attachments/assets/933f4267-25d3-4c46-ae59-d85b6ddc057a" />

# Exploring GoodReads Reviews: _Children Books' One-Star Reviews_

**Team:** Keai, Melody, Sofia

We studied book reviews from GoodReads, the world's largest site for readers, using a dataset provided by the University of California, San Diego. We looked specifically at one-star reviews within the genre of children's books. We found that among one-star reviews with complaints of inappropriateness, concerns of age-appropriateness led as the most common theme. Across reviews flagged with age-appropriateness complaints, concerns of bad-influences, crude-language, and depictions of drugs/alcohol were significantly more common. Among total reviews, those flagged with racism complaints were fourth most common overall, and the least commonly associated with age-appropriateness to a significant degree. 

## Research question and motivation

**Research question:** Among one-star reviews of children’s books on Goodreads, what share of the reviews are complaints of appropriateness and which topics or themes do they judge as inappropriate, particularly for the intended child audience?

Our research question stems from an interest in recent American political and cultural discourse surrounding book bans of children’s books. In just the 2025-2026 school year, close to 12,000 books have been banned in public schools nationwide. Heated conversations around rising censorship have come to the mainstream, and deciding what counts as appropriate content for children has become an increasingly contentious topic. In recent years, banned content often involves themes of gender identity, LGBTQ+ awareness, and the lived experiences of racial/ethnic groups.

While we are curious about objections towards content matter, we expect a majority of these one-star reviews to consist of dissatisfaction towards quality of storytelling. We are interested in exploring how text analysis of one-star reviews may reveal the values and literary standards held by readers (particularly by parental figures/adults actually writing the reviews). Finding out what constitutes appropriate content for a children’s book may reflect slices of the cultural moment.


## Data

- **Source:** UCSD Goodreads Book Graph dataset
- **Unit of analysis:** One user review of one children's book
- **Coverage:** The cleaned dataset contains 9,725 English-language one-star reviews of books in the Goodreads children's category, dated 2007–2017. The analysis includes 8,801 reviews after excluding reviews with fewer than 10 words.
- **Access and ethics:** Although the dataset is publicly accessible, it contains user-generated content and user identifiers. We should avoid disclosing identifying information and report findings at an aggregate level.
Additionally, we cannot confirm whether users have actually read the books they reviewed, which raises concerns about the authenticity of some reviews.


We started with the children's-book subset of the UCSD Goodreads Book Graph and focused on one-star reviews to study the reasons behind the lowest ratings. We dropped reviews with missing text, used automated language detection to retain English reviews, and removed duplicate combinations of reviewer and review text. The cleaning notebook also explores reviews from 2015–2017. The analysis uses the cleaned export covering the full 2007–2017 period. See the [data cleaning notebook](https://github.com/sofiabbas17-cmyk/Goodreads-Team/blob/main/notebooks/01_clean_data.ipynb).


## Methods

**1.Keyword screening.** To find one-star reviews that may complain about appropriateness, we screened the 8,801 cleaned one-star reviews (English only, duplicates removed, at least 10 words) with a dictionary of trigger phrases. The phrases fall into five rule groups:

| Rule group | What it catches | Example trigger phrases |
|---|---|---|
| Explicit phrase | Explicit statements of inappropriateness | "inappropriate," "not age appropriate," "not suitable" |
| Evaluative term | Evaluative words about the content | "offensive," "vulgar," "crude," "immoral" |
| Intensity phrase | Content described as too intense | "too scary," "too violent," "too dark," "too disturbing" |
| Age-fit phrase | Mismatch between the book and the reader's age | "too old for," "too young for" |
| Audience phrase | Book described as not meant for children | "not for children," "not kid-friendly" |

Matching was case-insensitive. A review was kept if it contained at least one of these phrases, which gave us 224 reviews (2.5% of the one-star reviews).

Limitations for this part: Screening only retrieves candidate reviews; it does not decide whether a review is really a complaint about appropriateness. Some matches are false positives, for example a reviewer saying that they themselves are "too old for" a book, or a description of a "night too dark for comfort." These cases are resolved in the hand-labeling step that follows. More importantly, because the sample is built from trigger phrases, our results describe how many of the reviews containing a trigger phrase are genuine complaints about appropriateness, and which topics they raise. Reviews that complain about inappropriate content without using any of these phrases are never included, so the 224 reviews should be read as a lower bound on the number of appropriateness complaints, not as an estimate of all of them.

**（This is written by keai, keeps it just in case) Keyword screening.** We searched the 8,801 eligible reviews for words and phrases such as “inappropriate,” “not suitable,” “too scary,” and “not for kids.” The case-insensitive search flagged 224 candidates, all of which were exported for review. The triggering phrase was retained to show why each review was flagged.

**2.Hand labeling 50 sample first.** We first random pick 50 reviews as our sample from the total 163 reviews. And we hand label these reviews with 18 labels including: AGE-APPROPRIATENESS, RELIGION, RACISM, BODY-SHAMING, BAD-INFLUENCE, SCARY/DARK, ILLUSTRATIONS, ABUSE, ABLEISM, NON-FACTUAL, SEXISM, CLASSISM, VIOLENCE, WITCHCRAFT, CRUDE LANGUAGE, DRUGS/ALCOHOL, PREACHY, SEXUALITY. Our hand label rule is: as long as one review is relevant to any theme of the labels, we will put the label for that review. In short, we allow multiple labels for each inappropriate review in the 50 samples and also the whole 163 reviews.

**3.Three rounds of LLM labeling.** We totally ran 3 rounds of LLM labeling. See the LLM label notebook. We used Gemini API key for the 3 rounds of labeling. We used the label rules and extra rules to tell gemini how to label. Label rules just means we give each label detailed definition. and extra rules means we want to put something extra to tell gemini what to notice when doing the label. Below is the 3 versions of labels' definition and 2 versions of extra rules. Below is the 3 versions of lables' definition and 2 versions of extra rules:


(1)We First run LLM label with the 1st version of labels' definition and 1st version of extra rule with the 50 reviews sample. And the accuracy is: and we compared the result with our hand labels. And then we polish the LLM labels but the extra rules stay the same.

(2)And then we run second round for the same 50 samples, get the accuracy and compared the result with 

**（This is written by keai, keeps it just in case) Hand coding and comparison with Gemini.** We read the full text of a sample of candidates and coded whether the reviewer raised an appropriateness concern. Complaints about the plot or characters alone were coded as no. Confirmed complaints could receive multiple theme labels, such as age-appropriateness, bad influence, or violence. The project also saved Gemini theme labels for the complaints as a comparison with the human labels. Reviews without a keyword match could still contain appropriateness concerns, so the confirmed share measures complaints identified by this procedure.

**4.Exploratory text analysis.** We compared the keyword-matched and unmatched reviews using one- and two-word phrases that appeared in at least 15 reviews. We ranked phrases by a weighted log-odds score and removed selected author names, book-title terms, and trigger words from the comparison. For the unmatched group, we also inspected a random sample of 15 review excerpts and used an eight-topic non-negative matrix factorization (NMF) model on TF–IDF-weighted words to explore recurring complaints. See the [exploration notebook](https://github.com/sofiabbas17-cmyk/Goodreads-Team/blob/main/notebooks/02_explore_data.ipynb) and the [figure notebook](https://github.com/sofiabbas17-cmyk/Goodreads-Team/blob/main/notebooks/04_make_figures.ipynb).

<img width="1800" height="1900" alt="distinctive_terms_table" src="https://github.com/user-attachments/assets/f3771b2b-ae41-47f1-9a19-cbf36420662b" />


## Findings

### Finding 1: Top Themes Flagged with Inappropriateness Complaint

<img width="2688" height="1485" alt="top_ten_flagged_themes" src="https://github.com/user-attachments/assets/7bbef537-b0c0-4e02-a28c-8dfa9f8ba7bf" />

Only 2% of total one-star reviews were screened as containing complaints of inappropriateness. Among the 163 one-star reviews of children’s books, the top themes flagged with an inappropriateness complaint include “age-appropriateness”, “scary/dark”, “bad-influence”, “racism”, and “crude-language”. Reviews can be, and were almost always, tagged with multiple labels.

The theme of age-appropriateness is by far the most common, surpassing the second most common theme by about 40 percentage points. Age-appropriateness may seem like a trivial label to include, as we are looking at inappropriateness complaints of children’s books, but it is a more telling label than might appear. 

~70% of reviews were labeled with age-appropriateness concerns, meaning that ~30% of reviews had complaints of inappropriateness that did not involve the target demographic’s age. A valuable contrast is made here: themes/topics of inappropriateness are separated between being child-oriented and not. 

<img width="1846" height="1189" alt="themes_age_vs_other_bar" src="https://github.com/user-attachments/assets/81011b5d-6cd6-4753-898f-4f17c653071e" />


<img width="2784" height="1485" alt="top_flagged_themes_age" src="https://github.com/user-attachments/assets/4b5b6abe-a44d-44b6-a576-53c7e27a85c8" />

Because our research question is focused on what constitutes appropriate content for children’s books, we continued our analysis by filtering for reviews labeled with “age-appropriateness”. The label distribution as well as the order of most to least common themes changed, interestingly. Some themes dropped in ranking, while others rose. The labels of “scary/dark”, “bad-influence”, and “crude-language” went up to 31.9%, 28.3%, and 19.5%, respectively. 

In fact, four themes were labeled 100% of the time alongside the age-appropriate label. In the context of children’s content, complaints of bad-influence and drugs/alcohol are often (and in this case, always) associated with age-appropriateness.

<img width="2688" height="1485" alt="top_flagged_themes_age_all" src="https://github.com/user-attachments/assets/878c2139-f139-45ea-a6a3-636395fa7c05" />


### Finding 2: Age-Appropriateness Vs. General Appropriateness

<img width="2688" height="1778" alt="themes_age_vs_other_final" src="https://github.com/user-attachments/assets/2cb97b4b-adcf-4894-ae32-5c3af72049a5" />

Here we compare how often each theme appears in the two groups of reviews. For each theme, we calculate the percentage of age-appropriateness reviews that mention it and the percentage of all other reviews that mention it, then take the difference (in percentage points). Note that this differs from the share of a theme's reviews that carry the age-appropriateness label, reported in Finding 1.

A positive bar (purple) means that the theme is more common in reviews with age-appropriateness complaints than reviews without them, and a negative bar (red) means it is less common. Bad-influence, crude-language and drugs/alcohol were more common in age-appropriateness reviews, while racism was much less common. Non-factual, ableism and religion also leaned negative, but by smaller margins. 

<img width="2688" height="1778" alt="themes_age_vs_other" src="https://github.com/user-attachments/assets/cf50517a-7c81-44fa-b367-b129ebe9147b" />

However, when we take the confidence intervals into consideration, only a handful of labels turn out to be significant. For the remaining labels we found no clear evidence of a difference, but our sample is too small to rule one out. A larger sample, especially in the smaller group of reviews without age-appropriateness complaints, would give a fuller picture of which themes are associated with age-related versus general inappropriateness.

## Interpretation and limitations

- **Strongest claim supported:**
  
Within one-star reviews with inappropriate complaints, age-appropriateness leads as the most common themes. Across reviews flagged with age-appropriateness complaints, the themes of bad-influence, crude-language, and drugs/alcohol were significantly more common. Reviews flagged with racism complaints were fourth most common overall, and the least commonly associated with age-appropriateness to a significant degree. This supports the claim that reviewers are most concerned with children’s books containing content that will have a bad-influence on children and content that depicts drugs/alcohol and crude-language. Additionally, the topic of racism is a top complaint among children’s book reviews, but it is a complaint associated with general inappropriateness, rather than age-appropriateness. We suggest, then, that complaints of racism tend to be representational complaints, rather than child-oriented complaints.

- **Claim not supported:**

We should avoid claiming that this data explores what children think about the books being reviewed. As many reviews reveal, parental figures and other adults are the ones writing reviews. The genre of children’s books is unique for this reason. We can not know what the actual target audience feels about books. It is important to remember that children are a vulnerable grouping that do not get any say from book ratings to book bans.

- **Important limitations:**

1. Our data sample is not large enough to make broad conclusions about how relevant certain topics are in reviews.
2. These reviews are from the years 2007 to 2017. This means we can not confidently suggest what our findings may reflect in the current cultural moment. Rather, these findings give us a snapshot that perhaps acts as the precursor for what recent reviews reveal to us.

- **Social-science implications:**
  
These reviews offer a glimpse into the standards of morality and sensitive content that parents and adult readers have identified as appropriate for children. These reviews were written between 2007 and 2017, before the recent surge in book challenges and bans, so they cannot tell us if and how reviewers’ concerns have changed since. Instead, we can use these reviews as a baseline, and our methodology can be applied to more recent reviews as the data becomes available.

Only about 2% of one-star reviews were screened as containing complaints of inappropriateness. One-star reviewers on Goodreads are not congruous with those who formally challenge books in schools and libraries, so this figure should not be read as a measure of public concern about book content. It does suggest that, among these reviewers, content-based objections made up a small share of negative reviews during this period. This raises two questions for future work:

1. Do content-based complaints remain a small share of one-star reviews in more recent data, or has their share grown since 2017 as socio-political discourse over children's book content has intensified?
2. Among the remaining one-star reviews, which concerns dominate (for example, plot, characters, illustrations, or how well the book holds attention)? Comparing these shares would show how content-based complaints rank against other reasons for dissatisfaction.


## Reproducibility

- **Repository:** [Goodreads-Team on GitHub](https://github.com/sofiabbas17-cmyk/Goodreads-Team.git)
- **Environment:** From the repository root, run `uv sync --frozen` to set up the Python 3.13 environment, then select `.venv` as the notebook kernel. The cleaning notebook also requires `langdetect`, which is outside the lockfile. Install it with `uv pip install --python .venv/bin/python langdetect`. Set `GEMINI_API_KEY` locally if regenerating model labels.
- **Data access:** Open the [UCSD Goodreads Book Graph dataset page](https://cseweb.ucsd.edu/~jmcauley/datasets/goodreads.html) and download the [Children’s review file](https://mcauleylab.ucsd.edu/public_datasets/gdrive/goodreads/byGenre/goodreads_reviews_children.json.gz) under **By Genre**. Read the compressed file as JSON Lines, keep rows where `rating == 1`, and save them as `notebooks/goodreads_onestar.csv`. UCSD provides the data for academic use and asks users to avoid redistribution.

**Run order**

1. From `notebooks/`, run [01_clean_data.ipynb](https://github.com/sofiabbas17-cmyk/Goodreads-Team/blob/main/notebooks/01_clean_data.ipynb) to recreate `goodreads_onestar_clean.csv`.
2. From the same folder, run [02_explore_data.ipynb](https://github.com/sofiabbas17-cmyk/Goodreads-Team/blob/main/notebooks/02_explore_data.ipynb) to reproduce the keyword screen and exploratory text analysis. It creates a blank `inappropriate_to_code.csv` coding sheet. Keep any completed hand labels in a separate file before rerunning the export.
3. Use the completed hand labels for the theme analysis. To regenerate the Gemini labels, run [llm_label_code_final_version.ipynb](https://github.com/sofiabbas17-cmyk/Goodreads-Team/blob/main/notebooks/llm_label_code_final_version.ipynb) from `notebooks/` with the prepared `inappropriate_reviews_llm_labels_edit.csv` input.
4. From the repository root, use [sofia_branch_work.ipynb](https://github.com/sofiabbas17-cmyk/Goodreads-Team/blob/main/sofia_branch_work.ipynb) for the figure-generation cells and [llm_label_analysis.ipynb](https://github.com/sofiabbas17-cmyk/Goodreads-Team/blob/main/llm_label_analysis.ipynb) to analyze the saved `fourth_round_llm.csv` output.

## References

American Library Association. (2024, March 20). Book ban data. American Library Association. Www.Ala.Org. https://www.ala.org/bbooks/book-ban-data

dgoldberg. (2026, October 5). Nearly 12,000 school book bans nationwide in 2025-2026—Biggest number in a single year. PEN America. https://pen.org/press-release/nearly-12000-school-book-bans-in-2025-2026/
