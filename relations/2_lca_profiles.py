"""
vmp 2026-12-07

Package profiles of the latent class model (1_lca.Rmd): P(Yes) per question and package (theta), one heatmap per
number of packages c. Questions in a fixed topic order (as topic_order in common.R); packages ordered by the median
start year of their entries (earliest first). The last column is the share "Yes" in the whole sample.
Run from inside relations/ after 1_lca.Rmd. Reads data/lca/, writes fig/lca/profiles_c{c}.png.
"""

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

C_PLOT = [2, 3, 4, 5]
INK, MUTED = "#2b2a28", "#52514e"  # ink, grey_dark (as in temporal/common.R)
cmap = LinearSegmentedColormap.from_list("blues", ["#f5f9fe", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])

topics = {
    ("Monitoring", "harm"): ["murder coreligionists", "murder other religions", "murder other polities",
                             "non-lethal fighting"],
    ("Monitoring", "social norms"): ["prosocial norm adherence", "lying", "honouring oaths", "property crimes",
                                     "economic fairness", "gossiping", "laziness", "shirking risk",
                                     "disrespecting elders", "sex"],
    ("Monitoring", "ritual, purity"): ["ritual observance", "performance of rituals", "taboos", "personal hygiene",
                                       "sorcery"],
    ("Monitoring", "conversion"): ["conversion non-religionists"],
    ("High god", "power"): ["knowledge this world", "causal efficacy the world", "indirect causal efficacy the world",
                            "communicates with living"],
    ("High god", "character"): ["is unquestionably good", "positive emotion", "negative emotion"],
    ("High god", "nature"): ["is anthropomorphic", "possesses hunger", "is sky deity", "is chthonic"],
    ("High god", "exclusivity"): ["permissible to worship other god?"],
    ("High god", "elites"): ["is monarch fused", "is monarch manifestation", "is kin to elites", "other elite loyalty"],
}
order = [q for qs in topics.values() for q in qs]


def year(y):
    return f"{-int(y)} BCE" if y < 0 else f"{int(y)} CE"


os.makedirs("fig/lca", exist_ok=True)
for c in C_PLOT:
    theta = pd.read_csv(f"data/lca/theta_c{c}.csv").set_index("question")
    q = pd.read_csv(f"data/lca/q_c{c}.csv")
    names = [k for k in theta.columns if k.startswith("S")]
    assert set(order) == set(theta.index) - {"pi (class share)"}
    values = theta.loc[order, names + ["overall"]].to_numpy(float)

    # positions: rows with a small gap between topics, a larger one between monitoring and high god
    y_pos, pos, previous = [], 0.0, None
    topic_mid, family_top = [], []
    for (family, topic), qs in topics.items():
        if previous is not None:
            pos += 1.5 if family != previous else 0.3
        if family != previous:
            family_top.append((pos, family))
        topic_mid.append((pos + (len(qs) - 1) / 2, topic))
        y_pos += [pos + i for i in range(len(qs))]
        pos += len(qs)
        previous = family
    x_pos = list(range(c)) + [c + 0.3]  # gap before the overall column

    fig, ax = plt.subplots(figsize=(4.6 + 1.25 * (c + 1), 10.5))
    for i, y in enumerate(y_pos):
        for j, x in enumerate(x_pos):
            v = values[i, j]
            ax.add_patch(plt.Rectangle((x - 0.48, y - 0.46), 0.96, 0.92, color=cmap(v), linewidth=0))
            ax.text(x, y, f"{v:.2f}", ha="center", va="center", fontsize=8.5, color="white" if v > 0.55 else INK)
    for mid, topic in topic_mid:
        ax.text(c + 0.95, mid, topic, va="center", fontsize=9, color=MUTED, style="italic")

    for top, family in family_top:
        ax.text(-0.6, top - 0.95, family, ha="right", va="center", fontsize=10.5, color=INK, weight="bold")

    def header(k):
        e = q[q["package"] == k]
        return (f"{k}\n{len(e)} groups\nmedian {year(e['year_from'].median())}\n"
                f"{(e['year_from'] < 0).mean():.0%} before 0 CE\n{e['abrahamic'].mean():.0%} Abrahamic")

    for x, label in zip(x_pos, [header(k) for k in names] + [f"All\n{len(q)} groups\nmedian {year(q['year_from'].median())}\n"
                                                            f"{(q['year_from'] < 0).mean():.0%} before 0 CE\n"
                                                            f"{q['abrahamic'].mean():.0%} Abrahamic"]):
        ax.text(x, -0.8, label, ha="center", va="bottom", fontsize=8.5, color=INK, linespacing=1.35)
    ax.set_yticks(y_pos, order, fontsize=9.5, color=INK)
    ax.set_xticks([])
    ax.tick_params(length=0)
    ax.set_xlim(-0.55, c + 1.9)
    ax.set_ylim(max(y_pos) + 0.6, -5.6)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(f"Latent class model, {c} packages: probability of answering \"Yes\"", loc="left", fontsize=12, color=INK)
    fig.savefig(f"fig/lca/profiles_c{c}.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
