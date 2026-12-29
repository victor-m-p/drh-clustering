"""
Step 5 of the preprocessing. The data of the regression models over time (temporal/): one model per question,
answer ~ region x time with an expert intercept.

Sample: groups and texts with more than half of their land in the four world regions (Southwest Asia, Europe, Africa,
East Asia), with a start year from 3000 BCE up to (not including) 1500 CE, without eHRAF and Pulotu entries; entries
with at least one answer to a modelled question. The models of groups only (main, + Abrahamic) keep the groups.

World regions: an entry's region (its polygon) can span several world regions. The models code it by its shares of
land in the four, rescaled to sum to 1 (regionSouthwestAsia, regionEurope, regionAfrica, regionEastAsia; named as
brms names the coefficients of a region factor). An entry wholly in one region is coded as with a region factor; one
split 60/40 gets 60% of one region's intercept and slope and 40% of the other's. "region" is the largest of the four,
for counts and figures.

Questions: the parents supernatural monitoring present and supreme high god present, and their 36 child questions.
Two sets of child questions are modelled as one question each ("Yes" if any is "Yes"; an entry that answers only some
of the set is kept): murder of out-groups (2 questions) and elite ties of the high god (4). 34 questions in all.

Writes (to OUT_DIR):
- regression_data.csv: one row per entry and question; the model variables: the four region weights, time (start year
  in thousands of years, so 0 = 0 CE), text (1 for texts), abrahamic, expert; and region (the largest of the four)
- regression_data_ungrouped.csv: the 6 questions of the two sets, one by one (set: the set they are in), for the SI
- regression_sample_flow.csv: groups and texts left after each step, from all entries in the DRH tables

Run from inside preprocessing/ after 4_model_data.py.
"""

import pandas as pd
from constants import (OUT_DIR, regions, region_shares, region_weights, min_share_in_regions, year_min, year_max,
                       modelled_parents, grouped_questions)

answers = pd.read_csv(f"{OUT_DIR}/model_data.csv", low_memory=False)
entries = pd.read_csv(f"{OUT_DIR}/entries.csv")  # all group and text entries, answered or not

### sample: time window, regions, sources ###
in_window = entries[(entries["year_from"] >= year_min) & (entries["year_from"] < year_max)]
in_regions = in_window[in_window[region_shares].sum(axis=1) > min_share_in_regions]
source = in_regions["data_source"].fillna("")
in_sources = in_regions[(source != "eHRAF") & ~source.str.startswith("Pulotu")]
answers = answers[answers["entry_id"].isin(in_sources["entry_id"])]

### world regions: the shares in the four, rescaled to sum to 1, and the largest of them ###
shares = in_sources.set_index("entry_id")[region_shares]
weights = shares.div(shares.sum(axis=1), axis=0).round(4)
weights.columns = region_weights
weights["region"] = shares.idxmax(axis=1).map(dict(zip(region_shares, regions)))
answers = answers.drop(columns=["world_region"] + region_shares).merge(weights.reset_index(), on="entry_id")

### questions: the two parents and the child questions, with the two sets combined ###
answers = answers[(answers["family"] != "parent") | answers["question_short"].isin(modelled_parents)]
entry_columns = ["entry_id", "entry_name", "poll", "expert", "region"] + region_weights + ["year_from", "abrahamic"]

single = answers[~answers["question_short"].isin(grouped_questions)].copy()
single["question"] = single["question_short"]

ungrouped = answers[answers["question_short"].isin(grouped_questions)].copy()
ungrouped["question"] = ungrouped["question_short"]
ungrouped["set"] = ungrouped["question_short"].map(grouped_questions)

grouped = ungrouped.groupby(["set", "family"] + entry_columns, as_index=False)["answer_value"].max()  # 1 if any is 1
grouped = grouped.rename(columns={"set": "question"})

data = pd.concat([single, grouped], ignore_index=True)

### model variables ###
columns = ["question", "family"] + entry_columns + ["time", "text", "answer_value"]
for d in [data, ungrouped]:
    d["time"] = d["year_from"] / 1000  # thousands of years from 0 CE
    d["text"] = (d["poll"] == "text").astype(int)
data = data[columns].sort_values(["question", "entry_id"])
ungrouped = ungrouped[["set"] + columns].sort_values(["question", "entry_id"])

# checks: one answer per entry and question, 34 questions
assert not data.duplicated(["question", "entry_id"]).any()
assert data["question"].nunique() == 34 and ungrouped["question"].nunique() == 6

### sample flow ###
steps = {
    "all entries in the DRH tables": entries,
    "start year from 3000 BCE to before 1500 CE": in_window,
    "more than half of the land in the four world regions": in_regions,
    "not from eHRAF or Pulotu": in_sources,
    "answering at least one modelled question": data.drop_duplicates("entry_id"),
}
flow = pd.DataFrame([
    {"step": step, "group": (d["poll"] == "group").sum(), "text": (d["poll"] == "text").sum()}
    for step, d in steps.items()
])

### write ###
data.to_csv(f"{OUT_DIR}/regression_data.csv", index=False)
ungrouped.to_csv(f"{OUT_DIR}/regression_data_ungrouped.csv", index=False)
flow.to_csv(f"{OUT_DIR}/regression_sample_flow.csv", index=False)
print(flow.to_string(index=False))
print(f"answers: {len(data)} (groups: {(data['poll'] == 'group').sum()}); questions: {data['question'].nunique()}")
