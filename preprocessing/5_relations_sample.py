"""
vmp 2026-12-07 (from drh-networks data/prepare_shared.py, 2026-12-14)

Step 5 of the preprocessing. The relations sample: the one data set that the latent class, MIRT and Ising models in
relations/ are fitted on. Reads OUT_DIR/model_data.csv (from 4_model_data.py), the file the temporal models read.

Answers: as given (inferred answers left out). Conflicting answers (both "Yes" and "No" for the same entry and
question) count as missing, for children and parents.

Sample:
- group entries (Religious Group v5 and v6); no filter on region, time or source (eHRAF, Pulotu)
- both parents "Yes": supernatural monitoring present (2890) and supreme high god present (2919)
- at most MAX_MISSING of the 36 child questions missing (at least 75% answered)
All 36 child questions are kept; none are collapsed. The parents are constant here, so they are not in the matrix.

Writes (to OUT_DIR):
- relations_groups.csv: one row per entry (entry_id + one column per question; 0 = No, 1 = Yes, empty = missing)
- relations_questions.csv: question id, name, family (shg / mon), column name, answers, share "Yes", minority answers
- relations_entries.csv: name, years, region, tradition, source and expert per entry (same row order)

Run from inside preprocessing/ after 4_model_data.py.
"""

import pandas as pd
from constants import OUT_DIR, monitoring_questions, shg_questions

MAX_MISSING = 9
N_SCCSR_V3 = 316  # entries on SCCSR.v3 (2026-12-07); printed next to the current count so a change is noticed

# column order: supreme high god questions, then monitoring questions (as in constants.py)
parent_ids = [2890, 2919]
mon_questions = monitoring_questions
child_ids = shg_questions + mon_questions

data = pd.read_csv(f"{OUT_DIR}/model_data.csv", low_memory=False)
data = data[(data["poll"] == "group") & ~data["inferred"] & data["question_id"].isin(parent_ids + child_ids)]
print(f"groups with an answer to a parent or child question: {data['entry_id'].nunique()}")

# one value per entry and question; conflicting answers -> missing
answers = data.groupby(["entry_id", "question_id"])["answer_value"].agg(["nunique", "first"])
n_conflicting = (answers["nunique"] > 1).sum()
wide = answers["first"].where(answers["nunique"] == 1).unstack()
print(f"conflicting answers set to missing: {n_conflicting}")

# sample
both_yes = wide[(wide[parent_ids] == 1).all(axis=1)][child_ids]
n_missing = both_yes.isna().sum(axis=1)
shared = both_yes[n_missing <= MAX_MISSING].sort_index().astype("Int64")
print(f"both parents Yes: {len(both_yes)}; at most {MAX_MISSING} of {len(child_ids)} missing: {len(shared)}; "
      f"complete: {(n_missing == 0).sum()}; share missing: {shared.isna().to_numpy().mean():.3f}")
if len(shared) != N_SCCSR_V3:
    print(f"NOTE: {len(shared)} groups, {N_SCCSR_V3} on SCCSR.v3")
assert shared.index.is_unique and shared.shape[1] == 36

# questions
questions = data[["question_id", "question_short"]].drop_duplicates().set_index("question_id").loc[child_ids]
questions["family"] = ["shg"] * len(shg_questions) + ["mon"] * len(mon_questions)
questions["column"] = (
    questions["family"] + "_" + questions["question_short"].str.replace(r"[^A-Za-z0-9]+", "_", regex=True).str.strip("_")
)
questions["answered"] = shared.notna().sum()
questions["share_yes"] = shared.astype(float).mean().round(3)
questions["minority"] = pd.concat([(shared == 1).sum(), (shared == 0).sum()], axis=1).min(axis=1)
assert questions["column"].is_unique and (questions["minority"] > 0).all()

# entries
entries = (
    data[["entry_id", "entry_name", "year_from", "year_to", "world_region", "tradition", "abrahamic", "expert", "data_source"]]
    .drop_duplicates("entry_id").set_index("entry_id").loc[shared.index]
)
entries["n_missing"] = n_missing.loc[shared.index]

# write
shared.columns = questions["column"]
shared.reset_index().to_csv(f"{OUT_DIR}/relations_groups.csv", index=False)
questions.reset_index().to_csv(f"{OUT_DIR}/relations_questions.csv", index=False)
entries.reset_index().to_csv(f"{OUT_DIR}/relations_entries.csv", index=False)
