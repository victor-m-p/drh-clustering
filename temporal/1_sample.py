"""
Sample figure: entries by start year, region and source (groups, texts), Abrahamic vs. other.

Figure 1 of the paper. The entries of the regression models (preprocessing/5_regression_data.py): groups (2_main.Rmd)
and texts (4_texts.Rmd). Abrahamic coding from preprocessing/3_code_traditions.py.
One point per entry at its start year, jittered vertically; grey band: 800-200 BCE.

Figure: fig/paper/fig1_sample.jpg

Run from inside temporal/ after the preprocessing.
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

sys.path.insert(0, "../preprocessing")
from constants import regions, year_min, year_max  # the sample's regions (in this order) and time window

# colours as in common.R
color_abrahamic = "#8a63d2"  # purple
color_other = "#52514e"      # grey_dark
color_grid = "#e1e0d9"       # grey_light
color_band = "#ecebe6"       # grey_band
color_text = "#52514e"       # grey_dark
fig_dir = "fig/paper"
os.makedirs(fig_dir, exist_ok=True)

# data: one row per entry
d = pd.read_csv("../data/preprocessed/regression_data.csv")
entries = d[["entry_id", "poll", "region", "year_from", "abrahamic"]].drop_duplicates().sort_values("entry_id")
assert entries["entry_id"].is_unique
print(entries["poll"].value_counts())

# plot: one panel per region, groups above texts
rng = np.random.default_rng(1)
rows = {"group": 1, "text": 0}
labels = {"group": "groups", "text": "texts"}
fig, axes = plt.subplots(len(regions), 1, figsize=(8, 7), sharex=True)
for ax, region in zip(axes, regions):
    ax.axvspan(-800, -200, color=color_band, zorder=0, lw=0)
    for poll, y in rows.items():
        e = entries[(entries["region"] == region) & (entries["poll"] == poll)]
        jitter = rng.uniform(-0.22, 0.22, len(e))
        for abr, color in [(0, color_other), (1, color_abrahamic)]:
            sel = (e["abrahamic"] == abr).to_numpy()
            ax.scatter(e["year_from"][sel], y + jitter[sel], s=10, color=color, alpha=0.8, lw=0, zorder=2)
        ax.text(1.01, y, f"{len(e)} ({int(e['abrahamic'].sum())} Abr.)", transform=ax.get_yaxis_transform(),
                va="center", ha="left", fontsize=8, color=color_text)
    ax.set_title(region, loc="left", fontsize=10, fontweight="bold")
    ax.set_yticks(list(rows.values()), [labels[p] for p in rows])
    ax.set_ylim(-0.5, 1.5)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=color_grid, lw=0.6, zorder=1)
    ax.set_axisbelow(True)
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)

ticks = np.arange(year_min, year_max + 1, 500)
axes[-1].set_xticks(ticks, [f"{-t} BCE" if t < 0 else ("0" if t == 0 else f"{t} CE") for t in ticks], fontsize=8)
axes[-1].set_xlim(year_min - 50, year_max + 50)
axes[-1].set_xlabel("Start year")
handles = [plt.Line2D([], [], marker="o", ls="", color=c, markersize=5) for c in [color_abrahamic, color_other]]
fig.legend(handles, ["Abrahamic", "other"], loc="upper center", ncol=2, frameon=False, fontsize=9)
fig.tight_layout(rect=(0, 0, 0.97, 0.96))
fig.savefig(os.path.join(fig_dir, "fig1_sample.jpg"), dpi=300)
