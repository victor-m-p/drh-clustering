"""
The coding of Abrahamic entries from the DRH tagging tree: the tags that count as Abrahamic (Christian, Islamic, Jewish,
or the tag "Abrahamic"), and the entries included or excluded by hand. Used by 3_code_traditions.py (the coding) and
7_tradition_sheets.py (the review sheets, which also read the comments next to the tags in this file).

An entry is Abrahamic if any of these tags appears anywhere on the path of any of its tags (so sub-tags count). Tag
lists were reviewed against the full tag vocabulary of the group entries in SCCSR.v3 (2026-10-12), including the
Arabic- and French-language tags.
"""

import re
import pandas as pd

def tag_paths(entry_tags):
    """tag id -> ids on its path in the tagging tree (from rows that have a path)"""
    rows = entry_tags.dropna(subset=["entrytag_path"]).drop_duplicates("entrytag_id")
    return {
        int(r["entrytag_id"]): [int(i) for i in re.findall(r"\[(\d+)\]", r["entrytag_path"])]
        for _, r in rows.iterrows()
    }

def tag_ids(row, paths):
    """
    All tag ids on a row's path in the tagging tree (the tag itself and all its ancestors).
    Rows without a path (a few, in SCCSR.v3): the tag itself plus the full path of its parent.
    """
    if isinstance(row["entrytag_path"], str):
        return paths[int(row["entrytag_id"])]
    ids = [int(row["entrytag_id"])]
    if pd.notna(row["parent_entrytag_id"]):
        parent = int(row["parent_entrytag_id"])
        ids += paths.get(parent, [parent])
    return ids


def find_entries(entry_tags, entrytag_id, exclude=(), include=()):
    # an entry matches if any of the tags is anywhere on the path of any of its tags
    entrytag_id = set(entrytag_id)
    matched = entry_tags[entry_tags["tag_ids"].apply(lambda ids: bool(entrytag_id.intersection(ids)))]
    matched_entries = [e for e in matched["entry_id"].unique().tolist() if e not in exclude]
    matched_entries += [e for e in include if e not in matched_entries]

    return matched_entries


abrahamic_tags = [
    # Christian
    18,  # Christian Traditions
    774,  # Early Christianity
    775,  # Early Christianity
    915,  # Evangelicalism
    971,  # Methodism
    984,  # Medieval Christianity
    996,  # Roman Catholic
    999,  # Catholic
    1006,  # Christian Restorationism
    1014,  # Christianity of the Global south
    1015,  # Born Again Christianity
    1030,  # American Christianity
    1031,  # Pentecostal
    1032,  # Protestantism
    1169,  # Early Christian Monasticism in Egypt
    1377,  # Christian monasticism
    1424,  # Christian Theology
    1570,  # Christianity
    1573,  # Christian
    1575,  # Christianity
    43608,  # Celtic Christianity
    43643,  # Orthodox Christianity
    917,  # Protestantism
    1343,  # Baptists
    237,  # Chinese Christian Traditions (under Chinese Religion)
    39,  # Nestorianism
    797,  # Pentacostal (under African Religions)
    1017,  # Aladura
    1021,  # Orthodoxy (generic tag; only brings in Ansar-ud-deen, which is Islamic)
    1618,  # Christian (under Abrahamic)
    381,  # Orthodox/Eastern Christian (under Armenian Religion)
    1605,  # Coptic
    1571,  # Arianism
    1574,  # Arianism
    972,  # Montanism
    973,  # New Prophecy (Montanism)
    27694,  # Albigenses
    1330,  # Augustine
    977,  # Tertullian
    1416,  # Jesuits; Society of Jesus
    1471,  # Mendicant Orders
    1590,  # Spanish Catholicism
    1333,  # Liberation Theology
    1398,  # Christian Mysticism
    27686,  # United Missionary Church of Africa (UMCA)
    43680,  # Evangelical Church Winning All
    43709,  # Caribbean Christianity
    # Islamic
    24,  # Islamic traditions
    1305,  # Hispano-Islamic
    1390,  # Shi'a Islam
    1513,  # Islamic Theology
    27689,  # Islamic Law
    27702,  # Islamic Ethics
    43600,  # Sunni Islam
    1678,  # Islam (under Abrahamic); also brings in "Mauritius" (2518), a multi-religious island society
    997,  # Sufi (also brings in Baul Fakirs of Bengal, a Sufi-Vaishnava tradition)
    1470,  # Sufi Order
    1534,  # Islam (under African Religion)
    239,  # Chinese Islamic Traditions (under Chinese Religion)
    661,  # Islamic Traditions (under Indic Religious Traditions; see abrahamic_exclude)
    43635,  # الإسلام (Islam)
    43636,  # الديانة الإسلامية (Islamic religion)
    1507,  # شيعة (Shi'a)
    1509,  # إِمَامِيَّة (Imami Shi'a)
    1508,  # ٱثْنَا عَشَرِيَّة (Twelver Shi'a)
    43631,  # المذهب الحنفي (Hanafi school)
    43633,  # الدولة المرادية (Muradid state)
    27700,  # مجموعة سنية (Sunni group; French-language branch)
    43535,  # سنية مالكية (Maliki Sunni; French-language branch)
    43632,  # مجموعة حنفية (Hanafi group; French-language branch)
    1663,  # إباضية جزيرة جربة (Ibadis of Djerba; French-language branch)
    # Jewish
    27,  # Jewish Traditions (see abrahamic_exclude)
    43519,  # Judaism (under Abrahamic)
    1308,  # Judeans and Israelites
    1256,  # Early Jewish Literature (texts; brings in Ezra 9 and 4Q504; 2026-12-14)
    # Abrahamic
    905,  # Abrahamic (top level; Christian, Islam, Judaism and a few sub-tags below it)
]

# entries matched by the tags above that we exclude by hand (entry_id: reason)
abrahamic_exclude = {
    1293: "The Zapotec (-2000 to 2022): has a Roman Catholic tag, but the entry starts long before Christianity",
    810: "British Isles IV: Pre-Theodosian Roman Britain (-43 to 380): starts before Christianity",
    959: "Iron Age Britain: Romano-Celtic Era (-55 to 286): starts before Christianity (as 810)",
    441: "Worshipers of Śītalā: Hindu goddess cult; matched via Islamic Traditions under Indic (661)",
    1191: "Religion in Greco-Roman Alexandria: multi-religious city, Jews one group among several",
    1306: "Philistine Religion (-1200 to -600): Philistines, not Israelites; matched via Judeans and Israelites (1308)",
    # 189: "Israelite Religion (-1200 to -515): Iron Age, before the exile",
    # 2348: "Ancient Israelite Religion (Iron Age) (-1200 to -500): Iron Age, before the exile",
    # 1258: "Religion in Judah (-1000 to -586): Iron Age, before the exile (as 189, 2348)",
}

# entries without a matching tag that we include by hand (entry_id: reason)
abrahamic_include = {
    1958: "The Apostolic Faith Mission in Zimbabwe: Pentecostal church; only tagged 'African Religion'",
    2484: "Simon Kimbangu: the Kimbanguist church (African independent Christian); only tagged 'African Religions'",
    860: "Kimpa Vita: the Antonian movement (Kongolese Catholic); only tagged 'Bantu Religions'",
    2322: "The Umayyad State in the East (661-750): only tagged 'ruling group' (مجموعة حاكمة)",
    1776: "The Qadiriyya Order in Tunisia: Sufi order; only tagged 'Mysticism' and 'Religious Group (fr)'",
    300: "Israelite Religion (-1200 to -515): only tagged 'Canaanite Religions'; as 189 (same name and years)",
}
