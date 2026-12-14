"""
Step 4 of the preprocessing. The data the models read, for group and text entries:
- model_data.csv: one row per answer (entry x question), with the entry's variables
  - family "monitoring" / "shg": the 36 child questions; inferred = True where the answer is inferred from a "No" to
    the parent question ("No", except "Yes" for 3218, permissible to worship other gods). The temporal models and the
    relations sample leave these out.
  - family "parent": the parent questions (supernatural monitoring, supreme high god and supernatural beings
    present), as answered
  - conflicting answers are kept, weighted 1/n (weight column)
- entries.csv: one row per group and text entry in the DRH tables, answered or not (for the sample flow in
  temporal/6_numbers.Rmd)
Entry variables: poll (group / text), start and end year, world region, traditions, Abrahamic, literacy (missing when
no written language question is answered), expert, data source (e.g. eHRAF, Pulotu; empty for most entries).
The samples (region, time window, sources) are chosen in temporal/common.R and 5_relations_sample.py.
Run from inside preprocessing/ after 1_curate_answers.py, 2_curate_covariates.py and 3_code_traditions.py.
"""

import pandas as pd
from constants import DATA_DIR, OUT_DIR, monitoring_questions

### answers: child questions and parent questions ###
children = pd.read_csv(f"{OUT_DIR}/answers_subset_all_unconditional.csv")
children = children.dropna(subset=["answer_value"])
children["family"] = children["question_id"].isin(monitoring_questions).map({True: "monitoring", False: "shg"})
parents = pd.read_csv(f"{OUT_DIR}/answers_parents_all.csv")
parents["family"] = "parent"
answers = pd.concat([children, parents], ignore_index=True)
answers["answer_value"] = answers["answer_value"].astype(int)
answers["poll"] = answers["poll_name"].str.contains("Group").map({True: "group", False: "text"})
answers = answers[["entry_id", "poll", "poll_name", "question_id", "question_short", "family", "answer_value", "weight", "inferred"]]

### entry-level variables ###
entry_tags = pd.read_csv(f"{OUT_DIR}/entry_tags.csv")
traditions = ["islamic", "buddhist", "christian", "jewish", "hindu", "chinese"]
entries = entry_tags[["entry_id", "entry_name", "poll_name", "year_from", "year_to", "region_id", "abrahamic"] + traditions]
entries = entries[entries["poll_name"].str.contains("Group|Text")].copy()
entries["poll"] = entries["poll_name"].str.contains("Group").map({True: "group", False: "text"})
entries = entries.drop(columns="poll_name")
entries["abrahamic"] = entries["abrahamic"].astype(int)  # christian, islamic or jewish, or tagged "Abrahamic"

# one tradition per entry, in this priority (as in the old temporal/plot_traditions_time.py)
entries["tradition"] = "other"
for tradition in reversed(traditions):  # highest priority assigned last
    entries.loc[entries[tradition].astype(bool), "tradition"] = tradition
entries[traditions] = entries[traditions].astype(int)

# world region
region_data = pd.read_csv(f"{DATA_DIR}/region_data.csv")
region_data = region_data[["region_id", "world_region"]].drop_duplicates()
entries = entries.merge(region_data, on="region_id", how="left").drop(columns="region_id")

# literacy (see 2_curate_covariates.py)
literacy = pd.read_csv(f"{OUT_DIR}/entry_covariates.csv")[["entry_id", "literacy"]]
entries = entries.merge(literacy, on="entry_id", how="left")

# expert (lower-case name; see 1_curate_answers.py)
experts = pd.read_csv(f"{OUT_DIR}/entry_experts.csv")[["entry_id", "expert"]]
entries = entries.merge(experts, on="entry_id", how="left")

# data source (the samples leave out eHRAF and Pulotu entries)
sources = pd.read_csv(f"{DATA_DIR}/entry_data.csv", usecols=["entry_id", "data_source"]).drop_duplicates("entry_id")
entries = entries.merge(sources, on="entry_id", how="left")

### combine ###
model_data = answers.merge(entries.drop(columns="poll"), on="entry_id", how="left")

# sanity checks: every answer has its entry-level variables, and no rows were duplicated
assert len(model_data) == len(answers)
assert model_data[["year_from", "world_region", "expert"]].notna().all().all()
model_data["literacy"] = model_data["literacy"].astype("Int64")  # missing when unanswered

model_data.to_csv(f"{OUT_DIR}/model_data.csv", index=False)
print(f"answers: {len(model_data)} ({model_data['inferred'].sum()} inferred), entries: {model_data['entry_id'].nunique()}")

entries["literacy"] = entries["literacy"].astype("Int64")
entries.to_csv(f"{OUT_DIR}/entries.csv", index=False)
print(f"group and text entries: {len(entries)}")
