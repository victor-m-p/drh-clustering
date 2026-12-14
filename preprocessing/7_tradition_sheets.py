"""
Review sheets for the coding of religious traditions (3_code_traditions.py, traditions.py), for an expert. Not used by
the models. Writes three tab-separated sheets to tables/ (to import into a spreadsheet):
- coding_traditions_tags.tsv: the tags of each tradition
- coding_traditions_entries.tsv: the entries and their traditions
- coding_abrahamic.tsv: the entries of the temporal sample and whether they are Abrahamic
Run from inside preprocessing/ after 2_curate_covariates.py and 3_code_traditions.py.
"""

import re
import pandas as pd
from constants import DATA_DIR, OUT_DIR
from traditions import *  # tag lists, entries coded by hand, and tag_paths(), tag_ids(), find_entries()

entry_tags = pd.read_csv(f"{DATA_DIR}/entity_tags.csv")
paths = tag_paths(entry_tags)
entry_tags["tag_ids"] = entry_tags.apply(tag_ids, axis=1, paths=paths)

# the coding (3_code_traditions.py)
entry_metadata = pd.read_csv(f"{OUT_DIR}/entry_tags.csv")
coded_entries = {t: entry_metadata.loc[entry_metadata[t], "entry_id"].tolist()
                 for t in ["christian", "islamic", "jewish", "hindu", "chinese", "buddhist", "abrahamic"]}
christian_entries, islamic_entries, jewish_entries = coded_entries["christian"], coded_entries["islamic"], coded_entries["jewish"]
hindu_entries, chinese_entries, buddhist_entries = coded_entries["hindu"], coded_entries["chinese"], coded_entries["buddhist"]
abrahamic_entries = coded_entries["abrahamic"]

"""
Coding sheet for the six traditions, tab 1: tags (for review by an expert).

Entries: our sample (groups and texts; entry_covariates.csv). One row per tag on the lists above that matches at least
one of these entries (tags that only match religious places are left out, e.g. China, Zen Buddhism), plus the
n_unclassified tags (religious tree) with the most uncoded entries (in none of the six traditions) that have none of the
listed tags on their path. Columns:
- tradition: our current coding (several if a tag is on more than one list; "none" if on no list)
- comment: the comment next to the tag in the lists above (read from this file), "not used" notes, and the entries
  the tag brings in that we exclude by hand
- expert_tradition: empty, for the expert (copy the current tradition or change it)
- tag_id, tag, path (in the tagging tree, without the root "Religious Group")
- entries: entries in our sample matched through the tag (carrying it or a tag below it); texts: of which texts;
  uncoded: of which in none of the six traditions (what the tag could add)
- examples: up to three of these entries (earliest first), with their years
- entry_ids: all of these entries (entry ids, earliest first)
Writes tables/coding_traditions_tags.tsv (tab-separated, since fields contain commas; to import as a sheet).
"""

n_unclassified = 50
traditions = {
    "christian": christian_tags, "islamic": islamic_tags, "jewish": jewish_tags,
    "buddhist": buddhist_tags, "hindu": hindu_tags, "chinese": chinese_tags,
}
excludes = {
    "christian": christian_exclude, "islamic": islamic_exclude, "jewish": jewish_exclude,
    "buddhist": buddhist_exclude, "hindu": hindu_exclude, "chinese": chinese_exclude,
}

# comments next to the tags in the lists above, and the "not used" notes below them (read from this file)
source = open("traditions.py", encoding="utf-8").read()
comments = {}
tag_names = entry_tags.drop_duplicates("entrytag_id").set_index("entrytag_id")["entrytag_name"]
for tradition in traditions:
    block = re.search(rf"^{tradition}_tags = \[\n(.*?)^\]", source, re.S | re.M)
    if block is None:
        raise ValueError(f"tag list {tradition}_tags not found in traditions.py")
    notes = []
    for line in (line.strip() for line in block.group(1).splitlines()):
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
        elif line.startswith("#") and not re.match(r"#\s*\d+,", line) and "new tags" not in line:
            notes.append(line.lstrip("# "))
    note = " ".join(notes)
    for tag in re.findall(r"\b(\d{2,6})\b", note):
        comments.setdefault(int(tag), []).append(f"{tradition}: {note}")

# entries in our sample (groups and texts), and the tags they are matched through (their tags and all ancestors)
sample = pd.read_csv(f"{OUT_DIR}/entry_covariates.csv")
through = entry_tags[entry_tags["entry_id"].isin(sample["entry_id"])][["entry_id", "tag_ids"]].explode("tag_ids")
through = through.rename(columns={"tag_ids": "tag_id"}).drop_duplicates()
through["tag_id"] = through["tag_id"].astype(int)
through = through.merge(entry_metadata[["entry_id", "entry_name", "year_from", "year_to", "poll_name"]], on="entry_id")
through["text"] = through["poll_name"].str.contains("Text")

# entries a listed tag brings in that we exclude by hand from its tradition
entry_names = entry_metadata.drop_duplicates("entry_id").set_index("entry_id")["entry_name"]
for tradition, tags in traditions.items():
    for tag in tags:
        brought = sorted(set(through.loc[through["tag_id"] == tag, "entry_id"]) & set(excludes[tradition]))
        if brought:
            listing = "; ".join(f"{e} ({entry_names[e]})" for e in brought)
            comments.setdefault(tag, []).append(f"brings in entries excluded by hand from {tradition}: {listing}")

root = 8  # "Religious Group"

def path_names(tag):
    return " › ".join(str(tag_names.get(i, i)) for i in paths.get(tag, [tag]) if i != root)

def examples(tag):
    rows = through[through["tag_id"] == tag].sort_values("year_from").head(3)
    return "; ".join(f"{r.entry_name} ({'text, ' if r.text else ''}{r.year_from} to {r.year_to})" for r in rows.itertuples())

# listed tags (current coding), and the unclassified tags in the religious tree with the most uncoded entries
listed = {}
for tradition, tags in traditions.items():
    for tag in tags:
        listed.setdefault(tag, []).append(tradition)
n_entries = through.groupby("tag_id")["entry_id"].nunique()
uncoded_entries = entry_metadata.loc[~entry_metadata[list(traditions)].any(axis=1), "entry_id"]
n_uncoded = through[through["entry_id"].isin(uncoded_entries)].groupby("tag_id")["entry_id"].nunique()
listed_ids = set(listed)
religious = {t for t, p in paths.items() if p[0] == root and t != root}
unclassified = sorted(t for t in religious if not listed_ids.intersection(paths[t]))
unclassified = n_uncoded.reindex(unclassified).dropna().sort_values(ascending=False, kind="stable").head(n_unclassified).index

sheet = pd.DataFrame(
    [{"tag_id": t, "tradition": "; ".join(listed[t])} for t in listed]
    + [{"tag_id": int(t), "tradition": "none"} for t in unclassified]
)
sheet["comment"] = sheet["tag_id"].map(lambda t: " | ".join(comments.get(t, [])))
sheet["expert_tradition"] = ""
sheet["tag"] = sheet["tag_id"].map(tag_names)
sheet["path"] = sheet["tag_id"].map(path_names)
sheet["entries"] = sheet["tag_id"].map(n_entries).fillna(0).astype(int)
sheet["texts"] = sheet["tag_id"].map(through[through["text"]].groupby("tag_id")["entry_id"].nunique()).fillna(0).astype(int)
sheet["uncoded"] = sheet["tag_id"].map(n_uncoded).fillna(0).astype(int)
sheet = sheet[sheet["entries"] > 0]  # tags that only match religious places
sheet["examples"] = sheet["tag_id"].map(examples)
entry_ids = through.sort_values("year_from").groupby("tag_id")["entry_id"].apply(lambda e: "; ".join(map(str, e)))
sheet["entry_ids"] = sheet["tag_id"].map(entry_ids).fillna("")

# order: traditions as listed above (tags on several lists after their first), most entries first; then unclassified,
# most uncoded entries first
order = {t: i for i, t in enumerate(list(traditions) + ["none"])}
sheet["order"] = sheet["tradition"].str.split("; ").str[0].map(order)
sheet["rank"] = sheet["uncoded"].where(sheet["tradition"] == "none", sheet["entries"])
sheet = sheet.sort_values(["order", "rank", "entries"], ascending=[True, False, False], kind="stable").drop(columns=["order", "rank"])
sheet = sheet[["tradition", "comment", "expert_tradition", "tag_id", "tag", "path", "entries", "texts", "uncoded", "examples", "entry_ids"]]
assert not sheet.astype(str).apply(lambda c: c.str.contains("\t")).any().any()  # tabs separate the columns
sheet.to_csv("tables/coding_traditions_tags.tsv", sep="\t", index=False)
print(sheet["tradition"].value_counts().to_string())

"""
Coding sheet for the six traditions, tab 2: entries (for review by an expert).

One row per entry in our sample (groups and texts). Columns:
- coding: none (no tradition, "other"), by hand (included or excluded by hand for at least one tradition) or automatic
  (through the tags only); rows in this order, so the automatic ones can largely be skipped
- type: group or text
- notes: reasons for the hand coding; "several traditions"; "starts before the tradition" (christian before 0 CE,
  islamic before 600 CE, buddhist before 600 BCE)
- reviewed: empty, for the expert to tick
- christian, islamic, jewish, buddhist, hindu, chinese: "x" where we code the entry (several possible), for the expert
  to change
- entry_id, entry, years, world_region, expert (who coded the entry), tags (its tags outside the language tree)
Writes tables/coding_traditions_entries.tsv.
"""

starts = {"christian": 0, "islamic": 600, "buddhist": -600}  # entries starting earlier are flagged
coded = {t: set(e) for t, e in zip(traditions, [christian_entries, islamic_entries, jewish_entries,
                                                 buddhist_entries, hindu_entries, chinese_entries])}
includes = {
    "christian": christian_include, "islamic": islamic_include, "jewish": {},
    "buddhist": buddhist_include, "hindu": hindu_include, "chinese": {},
}
region_data = pd.read_csv(f"{DATA_DIR}/region_data.csv")[["region_id", "world_region"]].drop_duplicates("region_id")
entries = (
    entry_metadata[entry_metadata["entry_id"].isin(sample["entry_id"])]
    .drop_duplicates("entry_id")
    .merge(region_data, on="region_id", how="left")
)

# tags of each entry (all trees except language)
own = entry_tags[~entry_tags["entrytag_path"].fillna("").str.startswith("Language[")]
own_tags = own.groupby("entry_id")["entrytag_name"].apply(lambda t: "; ".join(dict.fromkeys(t)))


def notes(row):
    out = []
    for tradition in traditions:
        if row.entry_id in includes[tradition]:
            out.append(f"included by hand in {tradition}: {includes[tradition][row.entry_id]}")
        if row.entry_id in excludes[tradition]:
            out.append(f"excluded by hand from {tradition}: {excludes[tradition][row.entry_id]}")
    in_traditions = [t for t in traditions if row.entry_id in coded[t]]
    if len(in_traditions) > 1:
        out.append("several traditions")
    for tradition, start in starts.items():
        if tradition in in_traditions and row.year_from < start:
            out.append(f"starts before the tradition ({tradition}, {row.year_from})")
    return " | ".join(out)


by_hand = set().union(*includes.values(), *excludes.values())
entries["coding"] = "automatic"
entries.loc[entries["entry_id"].isin(by_hand), "coding"] = "by hand"
entries.loc[~entries["entry_id"].isin(set().union(*coded.values())), "coding"] = "none"
entries["type"] = entries["poll_name"].str.contains("Text").map({True: "text", False: "group"})
entries["notes"] = entries.apply(notes, axis=1)
entries["reviewed"] = ""
for tradition in traditions:
    entries[tradition] = entries["entry_id"].isin(coded[tradition]).map({True: "x", False: ""})
entries["entry"] = entries["entry_name"]
entries["years"] = entries["year_from"].astype(str) + " to " + entries["year_to"].astype(str)
entries["expert"] = entries["expert_name"]
entries["tags"] = entries["entry_id"].map(own_tags).fillna("")

entries["order"] = entries["coding"].map({"none": 0, "by hand": 1, "automatic": 2})
entries = entries.sort_values(["order", "type", "year_from"]).drop(columns="order")
columns = ["coding", "type", "notes", "reviewed", *traditions, "entry_id", "entry", "years", "world_region", "expert", "tags"]
entries = entries[columns]
assert not entries.astype(str).apply(lambda c: c.str.contains("\t")).any().any()  # tabs separate the columns
entries.to_csv("tables/coding_traditions_entries.tsv", sep="\t", index=False)
print(pd.crosstab(entries["coding"], entries["type"]).to_string())

"""
Coding sheet for "Abrahamic" (for review by an expert, e.g. as a tab next to the two above).

Abrahamic = christian, islamic or jewish (as coded above), or tagged "Abrahamic" (905). Used as a yes/no covariate in
the region x time models (temporal/3_abrahamic.Rmd), where it is almost the same as "from 0 CE" in Southwest Asia,
Europe and Africa; the entries that break this pattern carry most of the information, so they come first.

Rows: one per entry in the modeling window (groups and texts in our sample; Southwest Asia, Europe, Africa and East
Asia; start year from 3000 BCE to 1500 CE; without eHRAF and Pulotu). Columns:
- entry, years (BCE / CE)
- abrahamic: "x" where we code the entry as Abrahamic, for the expert to change
- reviewed, expert_comment: empty, for the expert
- check: "by hand" (included or excluded by hand), "breaks the pattern" (Abrahamic before 0 CE, or not Abrahamic from
  0 CE in Southwest Asia, Europe or Africa) or "automatic"; rows in this order
- notes: reasons for the hand coding, and why the entry breaks the pattern
- type (group or text), world_region, entry_id, expert (who coded the entry), tags (outside the language tree)
Writes tables/coding_abrahamic.tsv.
"""

western = ["Southwest Asia", "Europe", "Africa"]
window_regions = western + ["East Asia"]
hand = {
    "christian": (christian_include, christian_exclude), "islamic": (islamic_include, islamic_exclude),
    "jewish": ({}, jewish_exclude), "abrahamic": ({}, abrahamic_exclude),
}

ab = (
    entry_metadata[entry_metadata["entry_id"].isin(sample["entry_id"])]
    .drop_duplicates("entry_id")
    .merge(region_data, on="region_id", how="left")
)
source = ab["data_source"].fillna("")
ab = ab[
    ab["world_region"].isin(window_regions)
    & ab["year_from"].between(-3000, 1499)
    & (source != "eHRAF")
    & ~source.str.startswith("Pulotu")
].copy()
ab["is_abrahamic"] = ab["entry_id"].isin(abrahamic_entries)
ab["by_hand"] = ab["entry_id"].isin(set().union(*(set(i) | set(e) for i, e in hand.values())))
ab["breaks"] = (ab["is_abrahamic"] & (ab["year_from"] < 0)) | (
    ~ab["is_abrahamic"] & (ab["year_from"] >= 0) & ab["world_region"].isin(western)
)


def abrahamic_notes(row):
    out = []
    for tradition, (include, exclude) in hand.items():
        if row.entry_id in include:
            out.append(f"included by hand in {tradition}: {include[row.entry_id]}")
        if row.entry_id in exclude:
            out.append(f"excluded by hand from {tradition}: {exclude[row.entry_id]}")
    if row.is_abrahamic and row.year_from < 0:
        out.append("Abrahamic, starts before 0 CE")
    if not row.is_abrahamic and row.year_from >= 0 and row.world_region in western:
        out.append(f"not Abrahamic, starts from 0 CE in {row.world_region}")
    return " | ".join(out)


ab["check"] = "automatic"
ab.loc[ab["breaks"], "check"] = "breaks the pattern"
ab.loc[ab["by_hand"], "check"] = "by hand"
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
