"""
Review sheets for the Abrahamic coding (3_code_traditions.py, traditions.py), for an expert. Writes two tab-separated
sheets to tables/ (to import into a spreadsheet):
- coding_abrahamic_tags.tsv: the tags coded as Abrahamic (also read by temporal/6_numbers.Rmd, for the number of tags)
- coding_abrahamic.tsv: the entries of the temporal sample and whether they are Abrahamic
Run from inside preprocessing/ after 1_curate_answers.py and 3_code_traditions.py.
"""

import re
import pandas as pd
from constants import DATA_DIR, OUT_DIR
from traditions import tag_paths, tag_ids, abrahamic_tags, abrahamic_exclude, abrahamic_include

entry_tags = pd.read_csv(f"{DATA_DIR}/entity_tags.csv")
paths = tag_paths(entry_tags)
entry_tags["tag_ids"] = entry_tags.apply(tag_ids, axis=1, paths=paths)
tag_names = entry_tags.drop_duplicates("entrytag_id").set_index("entrytag_id")["entrytag_name"]

entry_metadata = pd.read_csv(f"{DATA_DIR}/entry_data.csv")
region_data = pd.read_csv(f"{DATA_DIR}/region_data.csv")[["region_id", "world_region"]].drop_duplicates("region_id")
entry_metadata = entry_metadata.merge(region_data, on="region_id", how="left")
abrahamic_entries = pd.read_csv(f"{OUT_DIR}/entry_abrahamic.csv").query("abrahamic == 1")["entry_id"]

# entries in our sample (groups and texts), and the tags they are matched through (their tags and all ancestors)
sample = pd.read_csv(f"{OUT_DIR}/answers.csv")
through = entry_tags[entry_tags["entry_id"].isin(sample["entry_id"])][["entry_id", "tag_ids"]].explode("tag_ids")
through = through.rename(columns={"tag_ids": "tag_id"}).drop_duplicates()
through["tag_id"] = through["tag_id"].astype(int)
through = through.merge(entry_metadata[["entry_id", "entry_name", "year_from", "year_to", "poll_name"]], on="entry_id")
through["text"] = through["poll_name"].str.contains("Text")

# tags of each entry (all trees except language)
own = entry_tags[~entry_tags["entrytag_path"].fillna("").str.startswith("Language[")]
own_tags = own.groupby("entry_id")["entrytag_name"].apply(lambda t: "; ".join(dict.fromkeys(t)))

"""
Sheet 1: the tags coded as Abrahamic. One row per tag in abrahamic_tags that matches at least one entry in our sample
(tags that only match religious places are left out). Columns:
- comment: the comment next to the tag in traditions.py, and the entries the tag brings in that we exclude by hand
- expert_abrahamic: empty, for the expert
- tag_id, tag, path (in the tagging tree, without the root "Religious Group")
- entries: entries in our sample matched through the tag (carrying it or a tag below it); texts: of which texts
- examples: up to three of these entries (earliest first), with their years
- entry_ids: all of these entries (entry ids, earliest first)
"""

# comments next to the tags in abrahamic_tags (read from traditions.py)
source = open("traditions.py", encoding="utf-8").read()
block = re.search(r"^abrahamic_tags = \[\n(.*?)^\]", source, re.S | re.M).group(1)
comments = {}
for line in (line.strip() for line in block.splitlines()):
    listed = re.match(r"(\d+),\s*#\s*(.*)", line)
    if listed:
        # keep what the comment adds to the tag name (e.g. "under Chinese Religion", or a translation)
        tag, comment = int(listed.group(1)), listed.group(2)
        name = str(tag_names.get(tag, ""))
        if name and comment.casefold().startswith(name.casefold()):
            comment = comment[len(name):].strip(" ;")
        if comment.startswith("(") and ")" in comment:  # "(under X); more" -> "under X; more"
            end = comment.index(")")
            comment = comment[1:end] + comment[end + 1:]
        if comment:
            comments.setdefault(tag, []).append(comment)

# entries a listed tag brings in that we exclude by hand
entry_names = entry_metadata.set_index("entry_id")["entry_name"]
for tag in abrahamic_tags:
    brought = sorted(set(through.loc[through["tag_id"] == tag, "entry_id"]) & set(abrahamic_exclude))
    if brought:
        listing = "; ".join(f"{e} ({entry_names[e]})" for e in brought)
        comments.setdefault(tag, []).append(f"brings in entries excluded by hand: {listing}")

root = 8  # "Religious Group"


def path_names(tag):
    return " › ".join(str(tag_names.get(i, i)) for i in paths.get(tag, [tag]) if i != root)


def examples(tag):
    rows = through[through["tag_id"] == tag].sort_values("year_from").head(3)
    return "; ".join(f"{r.entry_name} ({'text, ' if r.text else ''}{r.year_from} to {r.year_to})" for r in rows.itertuples())


tags = pd.DataFrame({"tag_id": abrahamic_tags})
tags["comment"] = tags["tag_id"].map(lambda t: " | ".join(comments.get(t, [])))
tags["expert_abrahamic"] = ""
tags["tag"] = tags["tag_id"].map(tag_names)
tags["path"] = tags["tag_id"].map(path_names)
tags["entries"] = tags["tag_id"].map(through.groupby("tag_id")["entry_id"].nunique()).fillna(0).astype(int)
tags["texts"] = tags["tag_id"].map(through[through["text"]].groupby("tag_id")["entry_id"].nunique()).fillna(0).astype(int)
tags = tags[tags["entries"] > 0]  # tags that only match religious places
tags["examples"] = tags["tag_id"].map(examples)
entry_ids = through.sort_values("year_from").groupby("tag_id")["entry_id"].apply(lambda e: "; ".join(map(str, e)))
tags["entry_ids"] = tags["tag_id"].map(entry_ids)

tags = tags.sort_values("entries", ascending=False, kind="stable")
tags = tags[["comment", "expert_abrahamic", "tag_id", "tag", "path", "entries", "texts", "examples", "entry_ids"]]
assert tags["tag_id"].is_unique
assert not tags.astype(str).apply(lambda c: c.str.contains("\t")).any().any()  # tabs separate the columns
tags.to_csv("tables/coding_abrahamic_tags.tsv", sep="\t", index=False)
print(f"Abrahamic tags matching the sample: {len(tags)} of {len(abrahamic_tags)}")

"""
Sheet 2: the entries of the temporal sample and whether they are Abrahamic.

Abrahamic is a yes/no covariate in the region x time models (temporal/3_abrahamic.Rmd), where it is almost the same as
"from 0 CE" in Southwest Asia, Europe and Africa; the entries that break this pattern carry most of the information,
so they come first.

Rows: one per entry in the modeling window (groups and texts in our sample; Southwest Asia, Europe, Africa and East
Asia; start year from 3000 BCE to 1500 CE; without eHRAF and Pulotu). Columns:
- entry, years (BCE / CE)
- abrahamic: "x" where we code the entry as Abrahamic, for the expert to change
- reviewed, expert_comment: empty, for the expert
- check: "by hand" (included or excluded by hand), "breaks the pattern" (Abrahamic before 0 CE, or not Abrahamic from
  0 CE in Southwest Asia, Europe or Africa) or "automatic"; rows in this order
- notes: reasons for the hand coding, and why the entry breaks the pattern
- type (group or text), world_region, entry_id, expert (who coded the entry), tags (outside the language tree)
"""

western = ["Southwest Asia", "Europe", "Africa"]
window_regions = western + ["East Asia"]

ab = entry_metadata[entry_metadata["entry_id"].isin(sample["entry_id"])].copy()
source = ab["data_source"].fillna("")
ab = ab[
    ab["world_region"].isin(window_regions)
    & ab["year_from"].between(-3000, 1499)
    & (source != "eHRAF")
    & ~source.str.startswith("Pulotu")
].copy()
ab["is_abrahamic"] = ab["entry_id"].isin(abrahamic_entries)
ab["breaks"] = (ab["is_abrahamic"] & (ab["year_from"] < 0)) | (
    ~ab["is_abrahamic"] & (ab["year_from"] >= 0) & ab["world_region"].isin(western)
)


def abrahamic_notes(row):
    out = []
    if row.entry_id in abrahamic_include:
        out.append(f"included by hand: {abrahamic_include[row.entry_id]}")
    if row.entry_id in abrahamic_exclude:
        out.append(f"excluded by hand: {abrahamic_exclude[row.entry_id]}")
    if row.is_abrahamic and row.year_from < 0:
        out.append("Abrahamic, starts before 0 CE")
    if not row.is_abrahamic and row.year_from >= 0 and row.world_region in western:
        out.append(f"not Abrahamic, starts from 0 CE in {row.world_region}")
    return " | ".join(out)


ab["check"] = "automatic"
ab.loc[ab["breaks"], "check"] = "breaks the pattern"
ab.loc[ab["entry_id"].isin(set(abrahamic_include) | set(abrahamic_exclude)), "check"] = "by hand"
ab["entry"] = ab["entry_name"]
era = lambda y: f"{-y} BCE" if y < 0 else f"{y} CE"
ab["years"] = ab["year_from"].map(era) + " to " + ab["year_to"].map(era)
ab["abrahamic"] = ab["is_abrahamic"].map({True: "x", False: ""})
ab["reviewed"] = ""
ab["expert_comment"] = ""
ab["notes"] = ab.apply(abrahamic_notes, axis=1)
ab["type"] = ab["poll_name"].str.contains("Text").map({True: "text", False: "group"})
ab["expert"] = ab["expert_name"]
ab["tags"] = ab["entry_id"].map(own_tags).fillna("")

ab["order"] = ab["check"].map({"by hand": 0, "breaks the pattern": 1, "automatic": 2})
ab = ab.sort_values(["order", "type", "year_from"]).drop(columns="order")
columns = ["entry", "years", "abrahamic", "reviewed", "expert_comment", "check", "notes",
           "type", "world_region", "entry_id", "expert", "tags"]
ab = ab[columns]
assert ab["entry_id"].is_unique
assert not ab.astype(str).apply(lambda c: c.str.contains("\t")).any().any()  # tabs separate the columns
ab.to_csv("tables/coding_abrahamic.tsv", sep="\t", index=False)
print(pd.crosstab([ab["check"], ab["abrahamic"]], ab["type"], margins=True).to_string())
