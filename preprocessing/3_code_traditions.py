"""
Step 3 of the preprocessing. Code each entry for six religious traditions (yes/no each) and Abrahamic, from the DRH
tagging tree. The tag lists and the entries coded by hand are in traditions.py.
Writes OUT_DIR/entry_tags.csv: all entries (entry_data.csv), with one column per tradition.
Run from inside preprocessing/.
"""

import pandas as pd
from constants import DATA_DIR, OUT_DIR
from traditions import *  # tag lists, entries coded by hand, and tag_paths(), tag_ids(), find_entries()

entry_tags = pd.read_csv(f"{DATA_DIR}/entity_tags.csv")
entry_metadata = pd.read_csv(f"{DATA_DIR}/entry_data.csv")
paths = tag_paths(entry_tags)
entry_tags["tag_ids"] = entry_tags.apply(tag_ids, axis=1, paths=paths)

# entries per tradition
christian_entries = find_entries(entry_tags, christian_tags, christian_exclude, christian_include)
islamic_entries = find_entries(entry_tags, islamic_tags, islamic_exclude, islamic_include)
jewish_entries = find_entries(entry_tags, jewish_tags, jewish_exclude)
hindu_entries = find_entries(entry_tags, hindu_tags, hindu_exclude, hindu_include)
chinese_entries = find_entries(entry_tags, chinese_tags, chinese_exclude)
buddhist_entries = find_entries(entry_tags, buddhist_tags, buddhist_exclude, buddhist_include)

# abrahamic: in any of the three traditions, or tagged "Abrahamic" (unless excluded by hand from one of the three)
abrahamic_tagged = find_entries(
    entry_tags, abrahamic_tags, set(christian_exclude) | set(islamic_exclude) | set(jewish_exclude) | set(abrahamic_exclude)
)
abrahamic_entries = sorted(set(christian_entries) | set(islamic_entries) | set(jewish_entries) | set(abrahamic_tagged))

# join with entry_metadata
entry_metadata["christian"] = entry_metadata["entry_id"].isin(christian_entries)
entry_metadata["islamic"] = entry_metadata["entry_id"].isin(islamic_entries)
entry_metadata["jewish"] = entry_metadata["entry_id"].isin(jewish_entries)
entry_metadata["hindu"] = entry_metadata["entry_id"].isin(hindu_entries)
entry_metadata["chinese"] = entry_metadata["entry_id"].isin(chinese_entries)
entry_metadata["buddhist"] = entry_metadata["entry_id"].isin(buddhist_entries)
entry_metadata["abrahamic"] = entry_metadata["entry_id"].isin(abrahamic_entries)

# write to csv
entry_metadata.to_csv(f"{OUT_DIR}/entry_tags.csv", index=False)
