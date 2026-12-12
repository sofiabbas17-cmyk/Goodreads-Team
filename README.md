# Exploring GoodReads Reviews: Children’s Books’ One-Star Reviews

## Project overview

- **Research question:** Among one-star reviews of children’s books on Goodreads, what share of the reviews are complaints of appropriateness and which topics or themes do they judge as inappropriate, particularly for the intended child audience?
- **Team members:** Melody, Keai, Sofia
- **Unit of analysis:** One user review of one children's book
- **Data source:** UCSD Goodreads Book Graph dataset
- **Main result:** Within one-star reviews with inappropriate complaints, age-appropriateness leads as the most common themes. Across reviews flagged with age-appropriateness complaints, the themes of bad-influence, crude-language, and drugs/alcohol were significantly more common. Reviews flagged with racism complaints were fourth most common overall, and the least commonly associated with age-appropriateness to a significant degree. This supports the claim that reviewers are most concerned with children’s books containing content that will have a bad-influence on children and content that depicts drugs/alcohol and crude-language. Additionally, the topic of racism is a top complaint among children’s book reviews, but it is a complaint associated with general inappropriateness, rather than age-appropriateness. We suggest, then, that complaints of racism tend to be representational complaints, rather than child-oriented complaints.
- **Important limitations:** 1. Our data sample is relatively small so we can’t make broad conclusions about how relevant certain topics are in reviews. 2. Our keyword screening method limits our sample to reviews screened to have complaints of inappropriateness. Potential candidate reviews may have been overlooked by this screening round. 3. These reviews are from the years 2007 to 2017. This means we can not confidently suggest what our findings may reflect in the current cultural moment. Rather, these findings give us a snapshot that perhaps acts as the precursor for what recent reviews reveal to us.

### Current run order

Run each script from the repository root after `uv sync --frozen`.

1. `uv run python scripts/01_preliminary_data_cleaning.py`: loads the raw reviews, keeps one-star reviews, drops short reviews, and runs the keyword screen. 
2. `uv run python scripts/02_hand_label_method.py`: [builds the hand-labeling set / processes hand-coded appropriateness and theme labels]. 
3. `uv run python scripts/03_llm_label_method.py`: labels reviews with an LLM via API. Requires an API key (see Data and privacy). 
4. `uv run python scripts/04_creating_visualizations.py`: [makes the figures used in `docs/`].

## Working together with GitHub

Do not do substantial project work directly on `main`. For each small task:

1. switch to `main` in GitHub Desktop and **Fetch origin**;
2. pull any new commits;
3. create a short br2anch named for the task, such as `document-data-source` or
   `add-first-figure`;
4. make one focused change;
5. inspect the changed files in GitHub Desktop;
6. commit with a message that describes the result;
7. publish the branch and open a pull request;
8. ask a teammate to review it;
9. merge only after the reviewer understands and approves the change;
10. switch back to `main` and pull the merged commit.

## Data and privacy

- **Source and access method:** `goodreads_reviews_children.json`, the children's-genre reviews file from the UCSD Goodreads Book Graph dataset (https://mengtingwan.github.io/data/goodreads.html). Download it from the dataset page.
- **Coverage:** English-language one-star reviews of children's books written 2007–2017. Reviews under 10 words were dropped, and a keyword screen was used to find candidate inappropriateness complaints. [Counts: 9,725 one-star reviews, 8,801 after dropping short reviews, 224 keyword candidates, 163 confirmed inappropriateness complaints.]
- **What may be committed:** [small derived files only, such as hand-coded labels and LLM label outputs, if the dataset's terms allow sharing review text].
- **What must stay outside GitHub:** the raw `goodreads_reviews_children.json` file, which is too large for GitHub, and any API keys.
- **How a new reader can obtain or reconstruct the data:** download the file from the link above, save it as `data/raw/goodreads_reviews_children.json` (this folder is gitignored), then run the scripts in the order below.
- **API key:** script 03 calls an LLM API. Set your key as an environment variable before running it (`export GEMINI_API_KEY=...`, or whatever your script reads). Never commit it.

Never commit passwords, API keys, tokens, `.env` files, private data, or files
you do not have permission to share. The template ignores `data/raw/` and
`data/private/`, but a `.gitignore` rule is not a substitute for checking every
commit.

## Results and interpretation

Complete this section as the analysis develops.

- **Main finding:** [Result with the relevant unit, count, or metric]
- **Evidence:** [Notebook, figure, or table that supports it]
- **Validation:** [Check, baseline, comparison, or inspected examples]
- **Limitations:** [Where the evidence or method can fail]
- **Strongest claim supported:** [A bounded conclusion]
- **Claim not supported:** [A tempting conclusion the project cannot make]

## Final project website

https://sofiabbas17-cmyk.github.io/Goodreads-Team/ 


