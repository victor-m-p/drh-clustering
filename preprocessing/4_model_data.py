"""
Step 4 of the preprocessing. The data the models read, for group and text entries:
- model_data.csv: one row per answer (entry x question), with the entry's variables
  - the answers of 1_curate_answers.py: family "monitoring" / "shg" (the 36 child questions) or "parent"
- entries.csv: one row per group and text entry in the DRH tables, answered or not (for the sample flow in
  temporal/6_numbers.Rmd)
Entry variables: poll (group / text), start and end year, world region, the shares of the entry's land in the four
world regions of the temporal models (share_southwest_asia, ...), Abrahamic, expert, data source (e.g. eHRAF, Pulotu;
empty for most entries).
The samples are chosen in 5_regression_data.py (temporal models) and 6_relations_data.py (relations models).
Run from inside preprocessing/ after 1_curate_answers.py and 3_code_traditions.py.
"""

import pandas as pd
from constants import DATA_DIR, OUT_DIR, regions, region_shares

answers = pd.read_csv(f"{OUT_DIR}/answers.csv")

### entry-level variables ###
entries = pd.read_csv(f"{DATA_DIR}/entry_data.csv")
entries = entries[["entry_id", "entry_name", "poll_name", "year_from", "year_to", "region_id", "data_source"]]
entries = entries[entries["poll_name"].str.contains("Group|Text")].copy()
entries["poll"] = entries["poll_name"].str.contains("Group").map({True: "group", False: "text"})
entries = entries.drop(columns="poll_name")

# Abrahamic (see 3_code_traditions.py)
abrahamic = pd.read_csv(f"{OUT_DIR}/entry_abrahamic.csv")
entries = entries.merge(abrahamic, on="entry_id", how="left")

# world region
region_data = pd.read_csv(f"{DATA_DIR}/region_data.csv")
region_data = region_data[["region_id", "world_region"]].drop_duplicates()
entries = entries.merge(region_data, on="region_id", how="left")

# shares of the entry's region (land area) in the four world regions of the temporal models (region_detailed.csv).
# A region assigned by hand (no polygon) has no shares: it is wholly in its world region.
detailed = pd.read_csv(f"{DATA_DIR}/region_detailed.csv")[["region_id", "world_region"] + region_shares]
for region, share in zip(regions, region_shares):
    detailed[share] = detailed[share].fillna((detailed["world_region"] == region).astype(float))
entries = entries.merge(detailed.drop(columns="world_region"), on="region_id", how="left").drop(columns="region_id")

# expert (lower-case name; see 1_curate_answers.py)
experts = pd.read_csv(f"{OUT_DIR}/entry_experts.csv")[["entry_id", "expert"]]
entries = entries.merge(experts, on="entry_id", how="left")

### combine ###
model_data = answers.merge(entries.drop(columns="poll"), on="entry_id", how="left")

# sanity checks: every answer has its entry-level variables, and no rows were duplicated
assert len(model_data) == len(answers)
assert model_data[["year_from", "world_region", "abrahamic", "expert"] + region_shares].notna().all().all()

model_data.to_csv(f"{OUT_DIR}/model_data.csv", index=False)
print(f"answers: {len(model_data)}, entries: {model_data['entry_id'].nunique()}")

entries.to_csv(f"{OUT_DIR}/entries.csv", index=False)
print(f"group and text entries: {len(entries)}")
