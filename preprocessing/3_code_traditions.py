"""
Step 3 of the preprocessing. Code each entry as Abrahamic (Christian, Islamic or Jewish) or not, from the DRH tagging
tree. The tags and the entries coded by hand are in traditions.py.
Writes (to OUT_DIR):
- entry_abrahamic.csv: all entries (entry_data.csv), with abrahamic = 1 / 0
- abrahamic_tags.csv: the tags coded as Abrahamic (id and name; their number is quoted in the paper)
Run from inside preprocessing/.
"""

import pandas as pd
from constants import DATA_DIR, OUT_DIR
from traditions import tag_paths, tag_ids, find_entries, abrahamic_tags, abrahamic_exclude, abrahamic_include

entry_tags = pd.read_csv(f"{DATA_DIR}/entity_tags.csv")
paths = tag_paths(entry_tags)
entry_tags["tag_ids"] = entry_tags.apply(tag_ids, axis=1, paths=paths)
abrahamic_entries = find_entries(entry_tags, abrahamic_tags, abrahamic_exclude, abrahamic_include)

entries = pd.read_csv(f"{DATA_DIR}/entry_data.csv")[["entry_id"]]
entries["abrahamic"] = entries["entry_id"].isin(abrahamic_entries).astype(int)
entries.to_csv(f"{OUT_DIR}/entry_abrahamic.csv", index=False)

tags = entry_tags[["entrytag_id", "entrytag_name"]].drop_duplicates("entrytag_id")
tags = tags[tags["entrytag_id"].isin(abrahamic_tags)].sort_values("entrytag_id")
assert len(tags) == len(abrahamic_tags)  # every listed tag is in the DRH tables
tags.to_csv(f"{OUT_DIR}/abrahamic_tags.csv", index=False)
print(f"Abrahamic entries: {entries['abrahamic'].sum()} of {len(entries)}")
