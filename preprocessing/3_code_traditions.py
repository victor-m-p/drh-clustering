"""
Step 3 of the preprocessing. Code each entry as Abrahamic (Christian, Islamic or Jewish) or not, from the DRH tagging
tree. The tags and the entries coded by hand are in traditions.py.
Entries tagged in SCCSR.v3 (TAGS_V3_DIR) are coded from the v3 tags, so their coding does not change: the tagging tree
in the newer dump is being reorganised (many tags without a path, some Abrahamic tags gone). Only entries with no tags
in v3 (the new entries) are coded from the tags in DATA_DIR. Paths are looked up within each set of tags.
Writes (to OUT_DIR):
- entry_abrahamic.csv: all entries (entry_data.csv), with abrahamic = 1 / 0
- abrahamic_tags.csv: the tags coded as Abrahamic (id and name; their number is quoted in the paper)
Run from inside preprocessing/.
"""

import pandas as pd
from constants import DATA_DIR, TAGS_V3_DIR, OUT_DIR
from traditions import tag_paths, tag_ids, find_entries, abrahamic_tags, abrahamic_exclude, abrahamic_include

def read_tags(folder):
    """entity_tags.csv of one dump, with the ids on each row's path (paths from the same dump)"""
    tags = pd.read_csv(f"{folder}/entity_tags.csv")
    paths = tag_paths(tags)
    tags["tag_ids"] = tags.apply(tag_ids, axis=1, paths=paths)
    return tags

tags_v3 = read_tags(TAGS_V3_DIR)
tags_new = read_tags(DATA_DIR)
tags_new = tags_new[~tags_new["entry_id"].isin(tags_v3["entry_id"])]  # only entries with no tags in v3
entry_tags = pd.concat([tags_v3, tags_new], ignore_index=True)
abrahamic_entries = find_entries(entry_tags, abrahamic_tags, abrahamic_exclude, abrahamic_include)

entries = pd.read_csv(f"{DATA_DIR}/entry_data.csv")[["entry_id"]]
entries["abrahamic"] = entries["entry_id"].isin(abrahamic_entries).astype(int)
entries.to_csv(f"{OUT_DIR}/entry_abrahamic.csv", index=False)

tags = tags_v3[["entrytag_id", "entrytag_name"]].drop_duplicates("entrytag_id")
tags = tags[tags["entrytag_id"].isin(abrahamic_tags)].sort_values("entrytag_id")
assert len(tags) == len(abrahamic_tags)  # every listed tag is in the v3 tags
tags.to_csv(f"{OUT_DIR}/abrahamic_tags.csv", index=False)
new = entries[entries["entry_id"].isin(tags_new["entry_id"])]
print(f"Abrahamic entries: {entries['abrahamic'].sum()} of {len(entries)}")
print(f"coded from the new tags (no tags in v3): {len(new)} entries, {new['abrahamic'].sum()} Abrahamic")
