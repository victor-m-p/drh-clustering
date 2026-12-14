"""
Step 6 of the preprocessing. The relations sample: the data the latent class, MIRT and Ising models in relations/ are
fitted on. Reads OUT_DIR/model_data.csv (from 4_model_data.py), as 5_regression_data.py does.

Answers: as given. Conflicting answers (both "Yes" and "No") are left out in 1_curate_answers.py, so they count as
missing.

Sample, for groups and texts alike (the models use the groups for now):
- no filter on region, time or source (eHRAF, Pulotu)
- both parents "Yes": supernatural monitoring present (2890) and supreme high god present (2919)
- at most MAX_MISSING of the 36 child questions missing
All 36 child questions are kept; none are combined. The parents are constant here, so they are not in the matrix.

Writes (to OUT_DIR):
- relations_answers.csv: one row per entry (entry_id + one column per question; 0 = No, 1 = Yes, empty = missing)
- relations_entries.csv: poll (group / text), name, years, Abrahamic and expert per entry (same row order)
- relations_questions.csv: question id, name, family (shg / mon) and column name in relations_answers.csv

Run from inside preprocessing/ after 4_model_data.py.
"""

import pandas as pd
from constants import OUT_DIR, monitoring_questions, shg_questions

MAX_MISSING = 9  # of 36, so at least 75% answered

# column order: supreme high god questions, then monitoring questions (as in constants.py)
parent_ids = [2890, 2919]
child_ids = shg_questions + monitoring_questions

data = pd.read_csv(f"{OUT_DIR}/model_data.csv", low_memory=False)
data = data[data["question_id"].isin(parent_ids + child_ids)]

# one row per entry, one column per question
wide = data.pivot(index="entry_id", columns="question_id", values="answer_value")

# sample
both_yes = wide[(wide[parent_ids] == 1).all(axis=1)][child_ids]
n_missing = both_yes.isna().sum(axis=1)
answers = both_yes[n_missing <= MAX_MISSING].sort_index().astype("Int64")

# entries (same row order as answers)
entries = (
    data[["entry_id", "poll", "entry_name", "year_from", "year_to", "abrahamic", "expert"]]
    .drop_duplicates("entry_id").set_index("entry_id").loc[answers.index]
)

# questions (column names of answers: family + question name)
questions = data[["question_id", "question_short"]].drop_duplicates().set_index("question_id").loc[child_ids]
questions["family"] = ["shg"] * len(shg_questions) + ["mon"] * len(monitoring_questions)
questions["column"] = (
    questions["family"] + "_" + questions["question_short"].str.replace(r"[^A-Za-z0-9]+", "_", regex=True).str.strip("_")
)
assert questions["column"].is_unique

### write ###
answers.columns = questions["column"]
answers.reset_index().to_csv(f"{OUT_DIR}/relations_answers.csv", index=False)
entries.reset_index().to_csv(f"{OUT_DIR}/relations_entries.csv", index=False)
questions.reset_index().to_csv(f"{OUT_DIR}/relations_questions.csv", index=False)
print(f"relations sample: {(entries['poll'] == 'group').sum()} groups, {(entries['poll'] == 'text').sum()} texts")
