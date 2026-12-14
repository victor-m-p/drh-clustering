"""
Step 1 of the preprocessing: the answers to the questions we model, and the expert of each entry.

Questions: the parent questions (supernatural beings, supernatural monitoring and supreme high god present) and their
36 child questions (constants.py), in the group (v5, v6) and text (v1.0) polls. Child questions are only asked when the
parent is "Yes". Only "Yes" (1) and "No" (0) answers are kept, as given; conflicting answers (both "Yes" and "No")
are left out.

Writes (to OUT_DIR):
- answers.csv: one row per answer. family: "monitoring" / "shg" (child questions) or "parent"
- answers_conflicting.csv: the conflicting answers left out (one row per entry and question)
- entry_experts.csv: the expert of each entry

Run from inside preprocessing/.
"""

import pandas as pd
from constants import DATA_DIR, OUT_DIR, question_coding, parent_coding, monitoring_questions, shg_questions, polls

### all answers ###
answers = pd.read_csv(f"{DATA_DIR}/answerset.csv", low_memory=False)
answers = answers[["poll_name", "entry_id", "question_id", "answer_value"]].drop_duplicates()

# Each poll numbers its questions; questionrelation.csv maps them to the same question in Religious Group (v6).
relation = pd.read_csv(f"{DATA_DIR}/questionrelation.csv")
answers = answers.merge(relation, on=["question_id", "poll_name"], how="inner")
# "Has other knowledge of this world" maps to the same question as "Has knowledge of this world": keep only the latter
answers = answers[~answers["question_id"].isin([3240, 4848, 8012])]
answers = answers.drop(columns="question_id").rename(columns={"related_question_id": "question_id"})
answers = answers[answers["poll_name"].isin(polls) & answers["answer_value"].isin([0, 1])]

### child and parent questions ###
names = pd.DataFrame(list((question_coding | parent_coding).items()), columns=["question_id", "question_short"])
names["question_id"] = names["question_id"].astype(int)  # the ids in constants.py are strings
answers = answers.merge(names, on="question_id", how="inner")
assert set(answers["question_id"]) == set(names["question_id"])

answers["family"] = "parent"
answers.loc[answers["question_id"].isin(monitoring_questions), "family"] = "monitoring"
answers.loc[answers["question_id"].isin(shg_questions), "family"] = "shg"
answers["poll"] = answers["poll_name"].str.contains("Group").map({True: "group", False: "text"})
answers = answers[["entry_id", "poll", "poll_name", "question_id", "question_short", "family", "answer_value"]]

# Conflicting answers: the entry answers the question both "Yes" and "No". Left out for now (31 in SCCSR.v3, 3 of them
# in the temporal models). NOTE: they could be modelled instead (e.g. weighted 0.5 each); answers_conflicting.csv
# lists them.
n_answers = answers.groupby(["entry_id", "question_id"])["answer_value"].transform("size")
conflicting = answers[n_answers > 1].drop(columns="answer_value").drop_duplicates()
answers = answers[n_answers == 1]

### expert per entry ###
# Used for the expert intercept, (1 | expert), in the temporal models. expert_id is not a person id in SCCSR.v3 (one id
# can have several names, e.g. 708), so "expert" is the expert's name in lower case (this merges e.g. "Ltaief Zorgui"
# and "ltaief zorgui").
experts = pd.read_csv(f"{DATA_DIR}/entry_data.csv")
experts = experts[experts["entry_id"].isin(answers["entry_id"])]
experts = experts[["entry_id", "entry_name", "poll_name", "year_from", "year_to", "expert_id", "expert_name", "editor_name"]]
experts["expert"] = experts["expert_name"].str.lower().str.split().str.join(" ")
experts["n_entries_expert"] = experts.groupby("expert")["entry_id"].transform("count")

### write ###
answers.to_csv(f"{OUT_DIR}/answers.csv", index=False)
conflicting.to_csv(f"{OUT_DIR}/answers_conflicting.csv", index=False)
experts.to_csv(f"{OUT_DIR}/entry_experts.csv", index=False)

print(f"answers: {len(answers)}; entries: {answers['entry_id'].nunique()}; conflicting (left out): {len(conflicting)}; "
      f"experts: {experts['expert'].nunique()}")
