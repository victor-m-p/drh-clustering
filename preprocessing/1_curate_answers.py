"""
Step 1 of the preprocessing: the answers to the questions we model, and the expert of each entry.

Questions: the parent questions (supernatural beings, supernatural monitoring and supreme high god present) and their
36 child questions (constants.py), in the group (v5, v6) and text (v1.0) polls. Only "Yes" (1) and "No" (0) answers
are kept.

Writes (to OUT_DIR):
- answers_parents_all.csv: the parent questions, as answered
- answers_subset_groups.csv: the child questions as answered, groups only. One row per entry and question (missing =
  not answered); weight = 1 / number of answers, so conflicting "Yes" and "No" answers get 0.5 each.
- answers_subset_all_unconditional.csv: the child questions, groups and texts, with answers inferred from a "No" to
  the parent question (inferred column; see below)
- entry_experts.csv: the expert of each entry

Run from inside preprocessing/.
"""

import numpy as np
import pandas as pd
from constants import DATA_DIR, OUT_DIR, question_coding, parent_coding, parent_question, infer_yes, polls


def add_weight(answers):
    # weight = 1 / number of answers of the entry to the question
    answers["weight"] = 1 / answers.groupby(["entry_id", "question_id"])["entry_id"].transform("size")
    return answers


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

### parent questions, as answered ###
parent_names = pd.DataFrame(list(parent_coding.items()), columns=["question_id", "question_short"])
parent_names["question_id"] = parent_names["question_id"].astype(int)  # the ids in constants.py are strings
parents = answers.merge(parent_names, on="question_id", how="inner")
parents["inferred"] = False
parents = add_weight(parents)

### child questions, as answered ###
child_names = pd.DataFrame(list(question_coding.items()), columns=["question_id", "question_short"])
child_names["question_id"] = child_names["question_id"].astype(int)
children = answers.merge(child_names, on="question_id", how="inner")
assert set(parent_question) - {2919} == set(children["question_id"])

# one row per entry and child question: questions the entry did not answer get a missing answer
entries = children[["entry_id", "poll_name"]].drop_duplicates()
questions = children[["question_id", "question_short"]].drop_duplicates()
grid = entries.merge(questions, how="cross")
children = grid.merge(children, on=["entry_id", "poll_name", "question_id", "question_short"], how="left")
children = children[["entry_id", "question_id", "poll_name", "question_short", "answer_value"]]
children = add_weight(children)
assert round(children["weight"].sum()) == len(entries) * len(questions)

"""
Inferred answers. Child questions are only asked when the parent is "Yes":
- 2890 (supernatural monitoring present) -> monitoring questions
- 2919 (supreme high god present) -> supreme high god questions
When the parent is "No", we infer "No" for the unanswered child questions (inferred = True), except "Yes" for 3218
(permissible to worship other gods). Nothing is inferred when the parent is answered both "Yes" and "No".

2919 (supreme high god present) is used as answered, although it is itself a child of 2893 (supernatural beings
present): no "No" is inferred from a 2893 "No" (dropped 2026-11-23). Many entries with 2893 "No" are Abrahamic, so their
coders probably read "supernatural beings" as beings other than God.
"""

# parent answer per entry: 0 = "No", 1 = "Yes", in between = both
parent_answers = (
    parents.groupby(["entry_id", "question_id"])["answer_value"].mean()
    .reset_index()
    .rename(columns={"question_id": "parent_question_id", "answer_value": "parent_answer"})
)

# entries that answered only parent questions get a row for each child question (all missing)
parent_only = parents.loc[~parents["entry_id"].isin(children["entry_id"]), ["entry_id", "poll_name"]].drop_duplicates()
parent_only = parent_only.merge(questions, how="cross")
parent_only["weight"] = 1.0
unconditional = pd.concat([children, parent_only], ignore_index=True)

unconditional["parent_question_id"] = unconditional["question_id"].map(parent_question)
unconditional = unconditional.merge(parent_answers, on=["entry_id", "parent_question_id"], how="left")
assert not (unconditional["answer_value"].notna() & (unconditional["parent_answer"] == 0)).any()
unconditional["inferred"] = unconditional["answer_value"].isna() & (unconditional["parent_answer"] == 0)
unconditional.loc[unconditional["inferred"], "answer_value"] = (
    unconditional.loc[unconditional["inferred"], "question_id"].isin(infer_yes).astype(int)
)
unconditional = unconditional.drop(columns=["parent_question_id", "parent_answer"])

# keep entries with at least one answer, given or inferred
unconditional = unconditional[unconditional.groupby("entry_id")["answer_value"].transform("count") > 0]

# check: without the inferred answers, the entries with child answers are as above
check = unconditional[unconditional["entry_id"].isin(children["entry_id"])].copy()
check.loc[check["inferred"], "answer_value"] = np.nan
assert check[children.columns].reset_index(drop=True).equals(children)

### expert per entry ###
# Used for the expert intercept, (1 | expert), in the temporal models. expert_id is not a person id in SCCSR.v3 (one id
# can have several names, e.g. 708), so "expert" is the expert's name in lower case (this merges e.g. "Ltaief Zorgui"
# and "ltaief zorgui").
experts = pd.read_csv(f"{DATA_DIR}/entry_data.csv")
experts = experts[experts["entry_id"].isin(unconditional["entry_id"]) | experts["entry_id"].isin(parents["entry_id"])]
experts = experts[["entry_id", "entry_name", "poll_name", "year_from", "year_to", "expert_id", "expert_name", "editor_name"]]
experts["expert"] = experts["expert_name"].str.lower().str.split().str.join(" ")
experts["n_entries_expert"] = experts.groupby("expert")["entry_id"].transform("count")

### write ###
parents.to_csv(f"{OUT_DIR}/answers_parents_all.csv", index=False)
children[children["poll_name"].str.contains("Group")].to_csv(f"{OUT_DIR}/answers_subset_groups.csv", index=False)
unconditional.to_csv(f"{OUT_DIR}/answers_subset_all_unconditional.csv", index=False)
experts.to_csv(f"{OUT_DIR}/entry_experts.csv", index=False)

print(f"parent answers: {len(parents)}; child questions: {len(entries)} entries x {len(questions)} questions; "
      f"inferred: {unconditional['inferred'].sum()}; experts: {experts['expert'].nunique()}")
