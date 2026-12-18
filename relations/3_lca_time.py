"""
vmp 2026-12-07

Packages of the latent class model (1_lca.Rmd) over time: share of the groups in each package (exploratory).
A rolling window of BIN_WIDTH years, moved in steps of STEP years. A group is placed at its start year (year_from), as in
the temporal models, so long-running entries count only around their start. (Shares counting a group in every window that its dates
overlap are saved in the csv as *_active.) The share is the
mean P(package | group) in the window, so uncertain groups are split between packages. The plot starts at X_MIN,
because earlier windows are too thin (number of groups per window: in the csv).
Added here: a 95% bootstrap band (groups resampled; the packages are kept fixed,
so the band does not include uncertainty about the packages themselves, or about which groups are in the DRH).
Run from inside relations/ after 1_lca.Rmd. Argument: number of packages (default 3).
Writes fig/lca/time_c{c}.png, data/lca/time_c{c}.csv.
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

c = int(sys.argv[1]) if len(sys.argv) > 1 else 3
BIN_WIDTH, STEP = 500, 100
X_MIN = -800  # first window centre (earlier windows have too few groups)
N_BOOT = 2000
# colours as in temporal/common.R; the first three as package_colors in common.R
COLORS = ["#0072B2", "#009E73", "#CC3311", "#E69F00", "#52514e"]  # blue, green, red, amber, grey_dark
INK, MUTED, GRID = "#2b2a28", "#52514e", "#e1e0d9"  # ink, grey_dark, grey_light

q = pd.read_csv(f"data/lca/q_c{c}.csv")
os.makedirs("fig/lca", exist_ok=True)
names = [f"S{c}{'ABCDE'[i]}" for i in range(c)]
P = q[names].to_numpy()
last = (q["year_from"].max() - BIN_WIDTH // 2) // STEP * STEP
centres = np.arange(X_MIN, last + 1, STEP)
start, end = centres - BIN_WIDTH // 2, centres + BIN_WIDTH // 2


def shares(year_from, year_to, weights):
    """windows x packages: weighted mean of P; weights = how often each group is drawn"""
    inside = ((year_from[None, :] <= end[:, None]) & (year_to[None, :] >= start[:, None])) * weights[None, :]
    with np.errstate(invalid="ignore"):
        return inside @ P / inside.sum(axis=1, keepdims=True), inside.sum(axis=1)


year_from, year_to = q["year_from"].to_numpy(), q["year_to"].to_numpy()
share, n = shares(year_from, year_from, np.ones(len(q)))
rng = np.random.default_rng(1)
boot = np.stack([shares(year_from, year_from, np.bincount(rng.integers(len(q), size=len(q)), minlength=len(q)))[0]
                 for _ in range(N_BOOT)])
low, high = np.nanpercentile(boot, [2.5, 97.5], axis=0)

# the same, counting a group in every window that its dates overlap (check; not plotted)
share_active, n_active = shares(year_from, year_to, np.ones(len(q)))
out = pd.DataFrame({"centre": centres, "n": n.astype(int), "n_active": n_active.astype(int)})
for i, k in enumerate(names):
    out[k], out[f"{k}_low"], out[f"{k}_high"], out[f"{k}_active"] = share[:, i], low[:, i], high[:, i], share_active[:, i]
out.to_csv(f"data/lca/time_c{c}.csv", index=False)


fig, ax = plt.subplots(figsize=(9, 4.6))
label_y = share[-1].copy()  # direct labels at the line ends, at least 0.06 apart
for a, b in zip(np.argsort(label_y)[:-1], np.argsort(label_y)[1:]):
    label_y[b] = max(label_y[b], label_y[a] + 0.06)
for i, k in enumerate(names):
    ax.fill_between(centres, low[:, i], high[:, i], color=COLORS[i], alpha=0.13, linewidth=0)
    ax.plot(centres, share[:, i], color=COLORS[i], linewidth=2, label=k)
    ax.text(centres[-1] + 45, label_y[i], k, va="center", fontsize=10, color=INK)
ax.set_ylim(0, 1)
ax.set_yticks(np.arange(0, 1.01, 0.2), [f"{v:.0%}" for v in np.arange(0, 1.01, 0.2)])
ax.set_ylabel("share of groups", color=MUTED)
ax.set_title(f"Packages by start year ({BIN_WIDTH}-year windows, 95% bootstrap bands)", loc="left", fontsize=12, color=INK)
ax.legend(frameon=False, ncols=c, loc="upper right", fontsize=9.5)
ax.set_xlabel("start year (centre of window)", color=MUTED)
ticks = np.arange(-500, last + 1, 500)
ax.set_xticks(ticks, [f"{-t} BCE" if t < 0 else ("0" if t == 0 else f"{t} CE") for t in ticks])
ax.set_xlim(centres[0] - 60, last + 150)
ax.grid(axis="y", color=GRID, linewidth=0.7)
ax.set_axisbelow(True)
ax.tick_params(length=0, colors=MUTED)
ax.tick_params(axis="x", pad=9)
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color(GRID)
fig.savefig(f"fig/lca/time_c{c}.png", dpi=200, bbox_inches="tight", facecolor="white")
