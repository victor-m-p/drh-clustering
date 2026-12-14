"""
Step 6 of the preprocessing: the table of the 36 child questions and their parent question (paper, Methods).
Writes tables/questions.csv and tables/questions.tex.
Run from inside preprocessing/.
"""

import os
import pandas as pd
from constants import question_coding, monitoring_questions

questions = pd.DataFrame(list(question_coding.items()), columns=["question_id", "question_short"])
questions["question_id"] = questions["question_id"].astype(int)
questions["parent"] = questions["question_id"].isin(monitoring_questions).map(
    {True: "supernatural monitoring", False: "supreme high god"}
)
questions = questions.rename(columns={"question_id": "Question ID", "question_short": "Question", "parent": "Parent Question"})
questions = questions.sort_values(by=["Parent Question", "Question ID"])

os.makedirs("tables", exist_ok=True)
questions.to_csv("tables/questions.csv", index=False)
questions.to_latex("tables/questions.tex", index=False)
