"""
Policy comparison: runs every policy on the same maps and produces the figure
and table for the Policy Comparison section of the report.

Policies (all start at (0, 0) with durability 100):
  random          uniformly random legal action (same as randomPOLICYtest.py)
  greedy          action with the highest *immediate* expected reward, no
                  lookahead; ties broken uniformly at random
  forward_search  OURS: depth-3 forward search over the belief, gamma = 0.95
                  (same as final_project.py)
  fully_observable  same depth-3 search, but the belief is the TRUE map
                  (same as optimalVSnonoptimal.py with optimal=True)

The total number of diamonds on each map is reported as an upper bound
(no policy can collect more), instead of a separate "perfect" policy.

The model (seed_creator, reward, get_possible_futures, ...) is loaded straight
from final_project.py; only its function definitions run (no animation).
Maps use RNG seeds 0, 1, 2, ... (skipping seeds that crash seed_creator) --
the same maps as every other experiment script.

Usage:
    python policy_comparison.py               # 100 maps
    python policy_comparison.py --maps 20

Outputs:
    results/policy_comparison_runs.csv    one row per (map, policy) run
    results/policy_comparison_table.tex   LaTeX table (needs booktabs + float packages)
    results/policy_comparison.png / .pdf  (a) diamonds vs blocks mined, (b) % found per map
    results/policy_curves.pdf / .png      panel (a) alone, sized for one paper column
    results/policy_recovery.pdf / .png    panel (b) alone, sized for one paper column
"""

import argparse
import ast
import csv
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace

import matplotlib
matplotlib.use("Agg")  # save figures to file, no pop-up windows
import matplotlib.pyplot as plt
import numpy as np

ROWS = 16
COLUMNS = 16
INITIAL_DURABILITY = 100
DEPTH = 3
GAMMA = 0.95
DIRS = [(0, 1), (1, 0), (0, -1), (-1, 0)]  # action % 4 -> (dx, dy)

# order used in the table and legend
POLICIES = ["random", "greedy", "forward_search", "fully_observable"]
LABELS = {
    "random": "Random",
    "greedy": "Greedy",
    "forward_search": "Forward search (ours)",
    "fully_observable": "Fully observable forward search",
}
SHORT = {  # used for the end-of-line labels in the figure
    "random": "Random", "greedy": "Greedy", "forward_search": "Ours",
    "fully_observable": "Fully observable",
}
KNOWLEDGE = {
    "random": "Partial", "greedy": "Partial", "forward_search": "Partial",
    "fully_observable": "Full",
}
COLORS = {  # categorical palette, fixed order
    "forward_search": "#257de0",  # blue
    "greedy": "#f47230",          # orange
    "random": "#00b894",          # aqua
    "fully_observable": "#6a4ce2",       # violet
}
INK, INK_2, GRID, AXIS = "#191919", "#666666", "#e5e5e5", "#999999"

# Figure font, to match the paper. "cm" = Computer Modern (LaTeX's default font);
# use "times" if your template is in Times (e.g. IEEE). Both ship with matplotlib.
PAPER_FONT = "cm"

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")  # all outputs go here


# ------------------------------------------------------------------ load model

def load_model(path=os.path.join(HERE, "final_project.py")):
    """Import only the imports + function definitions from final_project.py."""
    with open(path) as f:
        tree = ast.parse(f.read())
    keep = [n for n in tree.body
            if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef))]
    namespace = {}
    exec(compile(ast.Module(body=keep, type_ignores=[]), path, "exec"), namespace)
    return SimpleNamespace(**namespace)


M = load_model()


def true_belief(world):
    """Belief that puts probability 1 on the true contents (used by the fully observable policy)."""
    belief = np.zeros((*world.shape, 3))
    belief[world == 0] = [1, 0, 0]
    belief[world == 1] = [0, 1, 0]
    belief[world == -1] = [0, 0, 1]
    return belief


# ------------------------------------------------------------------ forward search

def action_value(a, state, H):
    """Q(state, a) with H steps of lookahead (same as the nested loops in final_project.py)."""
    R = M.reward(a, state)
    if H == 1:
        return R  # leaves: U = 0
    return R + GAMMA * sum(
        future["probability"] * forward_search(future, H - 1)
        for future in M.get_possible_futures(a, state)
    )


def forward_search(state, H):
    """U(state) = max over available actions of Q(state, a)."""
    if H == 0 or state["durability"] <= 0:
        return 0
    return max((action_value(a, state, H) for a in M.get_avail_actions(state)), default=0)


# ------------------------------------------------------------------ policies
# each takes (state, avail, rng) and returns an action

def choose_random(state, avail, rng):
    return int(rng.choice(avail))


def choose_greedy(state, avail, rng):
    R = np.array([M.reward(a, state) for a in avail])
    best = np.flatnonzero(np.isclose(R, R.max()))
    return avail[int(rng.choice(best))]  # ties -> random


def choose_forward_search(state, avail, rng):
    Q = [action_value(a, state, DEPTH) for a in avail]
    return avail[int(np.argmax(Q))]  # ties -> first action, as in final_project.py


CHOOSERS = {
    "random": choose_random,
    "greedy": choose_greedy,
    "forward_search": choose_forward_search,
    "fully_observable": choose_forward_search,  # same search, true-map belief
}


# ------------------------------------------------------------------ maps

def make_maps(num_maps):
    """RNG seeds 0, 1, 2, ...; seeds that hit seed_creator's edge bug are skipped."""
    maps, skipped, rng_seed = [], 0, 0
    while len(maps) < num_maps:
        np.random.seed(rng_seed)
        try:
            world = M.seed_creator(ROWS, COLUMNS)
        except IndexError:
            world = None  # known edge bug in seed_creator
        if world is not None and np.isin(world, [0, 1]).all():
            world[0, 0] = -1  # start block is already mined
            maps.append((rng_seed, world))
        else:
            skipped += 1
        rng_seed += 1
    return maps, skipped


# ------------------------------------------------------------------ simulation

def run_episode(job):
    """Run one episode of one policy on one map."""
    rng_seed, world, policy = job
    choose = CHOOSERS[policy]
    # RNG for random tie-breaks / random actions; random uses the same offset
    # as randomPOLICYtest.py so its results match that script exactly
    rng = np.random.default_rng(rng_seed + 100000 if policy == "random" else rng_seed)

    seed = world.copy()
    belief = (true_belief(seed) if policy == "fully_observable"
              else M.initialize_belief(ROWS, COLUMNS))
    state = {"xpos": 0, "ypos": 0, "durability": INITIAL_DURABILITY,
             "belief": belief, "probability": 1.0}
    state = M.update_belief(state, seed)

    diamonds, actions = 0, 0
    curve = [0]  # diamonds collected after each block mined
    start = time.perf_counter()
    while state["durability"] > 0 and actions < ROWS * COLUMNS:
        avail = M.get_avail_actions(state)
        if not avail:
            break
        actions += 1
        a = choose(state, avail, rng)
        assert a in avail, f"{policy} chose illegal action {a}"

        dx, dy = DIRS[a % 4]
        x, y = state["xpos"] + dx, state["ypos"] + dy
        if a <= 3:  # mine action
            if seed[x, y] == 1:
                diamonds += 1
            seed[x, y] = -1
            state["durability"] -= 1
            curve.append(diamonds)
        state["xpos"], state["ypos"] = x, y
        state = M.update_belief(state, seed)
    runtime = time.perf_counter() - start

    available = int(np.count_nonzero(world == 1))
    mined = INITIAL_DURABILITY - state["durability"]
    curve += [diamonds] * (INITIAL_DURABILITY + 1 - len(curve))  # pad if it stopped early
    return {
        "rng_seed": rng_seed,
        "policy": policy,
        "available_diamonds": available,
        "diamonds": diamonds,
        "recovery_pct": 100 * diamonds / available if available else float("nan"),
        "blocks_mined": mined,
        "actions": actions,
        "move_actions": actions - mined,
        "diamonds_per_block": diamonds / mined if mined else 0.0,
        "hit_action_limit": int(actions >= ROWS * COLUMNS),
        "ms_per_decision": 1000 * runtime / actions if actions else 0.0,
        "curve": curve,
    }


# ------------------------------------------------------------------ statistics

def mean_se(values):
    v = np.array(values, dtype=float)
    v = v[np.isfinite(v)]
    return v.mean(), (v.std(ddof=1) / np.sqrt(len(v)) if len(v) > 1 else 0.0)


def sign_test_p(wins, losses):
    """Exact two-sided sign test (ties dropped)."""
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def compute_summary(results):
    by = {p: {r["rng_seed"]: r for r in results if r["policy"] == p} for p in POLICIES}
    ours = by["forward_search"]
    summary = {}
    for p in POLICIES:
        rows = list(by[p].values())
        s = {k: mean_se([r[k] for r in rows]) for k in
             ("diamonds", "recovery_pct", "diamonds_per_block", "blocks_mined",
              "move_actions", "hit_action_limit", "ms_per_decision")}
        if p != "forward_search":
            # paired against ours, same maps: positive = ours collected more
            diffs = [ours[m]["diamonds"] - by[p][m]["diamonds"] for m in ours]
            s["diff"] = mean_se(diffs)
            s["wins"] = sum(d > 0 for d in diffs)
            s["ties"] = sum(d == 0 for d in diffs)
            s["losses"] = sum(d < 0 for d in diffs)
            s["p"] = sign_test_p(s["wins"], s["losses"])
        summary[p] = s
    # upper bound: every diamond on the map (same maps for every policy)
    summary["total"] = mean_se([r["available_diamonds"] for r in ours.values()])
    return summary


# ------------------------------------------------------------------ outputs

def print_summary(summary, n_maps):
    print(f"\n{'policy':>22} | {'diamonds':>12} | {'% found':>12} | {'dia/block':>13} | "
          f"{'moves':>12} | {'ms/dec':>7} | ours - this (W/T/L, p)")
    print("-" * 130)
    for p in POLICIES:
        s = summary[p]
        line = (f"{LABELS[p]:>22} | {s['diamonds'][0]:5.2f} ± {s['diamonds'][1]:4.2f} | "
                f"{s['recovery_pct'][0]:5.1f} ± {s['recovery_pct'][1]:4.1f} | "
                f"{s['diamonds_per_block'][0]:.3f} ± {s['diamonds_per_block'][1]:.3f} | "
                f"{s['move_actions'][0]:5.1f} ± {s['move_actions'][1]:4.1f} | "
                f"{s['ms_per_decision'][0]:7.2f} | ")
        if p == "forward_search":
            line += "--"
        else:
            line += (f"{s['diff'][0]:+.2f} ± {s['diff'][1]:.2f} "
                     f"({s['wins']}/{s['ties']}/{s['losses']}, p={s['p']:.1g})")
        print(line)
    m, se = summary["total"]
    print(f"{'Total on map':>22} | {m:5.2f} ± {se:4.2f} | 100.0         (upper bound)")
    print(f"(mean ± standard error over {n_maps} maps)")


def latex_p(p):
    if p < 1e-3:
        return "$<$0.001"
    return f"{p:.2f}"


def write_latex(summary, n_maps, path):
    """Single-column table for a two-column paper: exactly one column wide, so [H]
    (needs \\usepackage{float}) can place it right where it is in the text.
    Also needs \\usepackage{booktabs}."""
    lines = [
        r"\begin{table}[H]",
        r"  \centering",
        r"  \footnotesize",
        rf"  \caption{{Policy comparison over the same {n_maps} maps (means over maps).}}",
        r"  \label{tab:policy-comparison}",
        r"  \begin{tabular*}{\columnwidth}{@{\extracolsep{\fill}}lccc@{}}",
        r"    \toprule",
        r"    Policy & Diamonds & Found (\%) & Moves \\",
        r"    \midrule",
    ]
    for p in POLICIES:
        s = summary[p]
        name = SHORT[p]
        cells = [f"{s['diamonds'][0]:.1f}",
                 f"{s['recovery_pct'][0]:.1f}", f"{s['move_actions'][0]:.1f}"]
        if p == "forward_search":  # bold our row
            name = r"\textbf{" + name + "}"
            cells = [r"\textbf{" + c + "}" for c in cells]
        lines.append(f"    {name} & {' & '.join(cells)} \\\\")
    m, se = summary["total"]
    lines += [
        r"    \midrule",
        rf"    \textit{{Total on map}} & {m:.1f} & 100.0 & --- \\",
        r"    \bottomrule", r"  \end{tabular*}", r"\end{table}", "",
    ]
    with open(path, "w") as f:
        f.write("\n".join(lines))
    print("saved", path)


def style(ax):
    ax.tick_params(colors=INK_2)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.set_axisbelow(True)


def set_paper_font():
    """Use the same font as the LaTeX document for all figure text and numbers."""
    if PAPER_FONT == "times":
        plt.rcParams.update({"font.family": "STIXGeneral", "mathtext.fontset": "stix"})
    else:
        plt.rcParams.update({
            "font.family": "serif",
            "font.serif": ["cmr10"],          # Computer Modern Roman
            "mathtext.fontset": "cm",
            "axes.formatter.use_mathtext": True,
            "axes.unicode_minus": False,       # cmr10 has no unicode minus glyph
        })


def plot(results, n_maps, path_png, total):
    set_paper_font()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5), facecolor="white",
                                   gridspec_kw={"width_ratios": [1.35, 1]})

    # (a) collection curves: mean diamonds collected vs blocks mined
    blocks = np.arange(INITIAL_DURABILITY + 1)
    ends = {}
    for p in POLICIES:
        curves = np.array([r["curve"] for r in results if r["policy"] == p], dtype=float)
        mean = curves.mean(axis=0)
        ax1.plot(blocks, mean, color=COLORS[p], linewidth=2.6 if p == "forward_search" else 2,
                 label=LABELS[p], zorder=3)
        ends[p] = mean[-1]
    # upper bound: mean number of diamonds on the map
    ax1.axhline(total, color=INK_2, linestyle="--", linewidth=1.5, zorder=2)
    ends["total"] = total
    # direct labels at the right end, nudged apart so they don't overlap
    ymax = total
    placed = []
    for p in sorted(ends, key=lambda q: ends[q]):
        y = ends[p]
        for py in placed:
            if abs(y - py) < 0.055 * ymax:
                y = py + 0.055 * ymax
        placed.append(y)
        name = "Total on map" if p == "total" else SHORT[p]
        ax1.annotate(f"{name} {ends[p]:.1f}", xy=(INITIAL_DURABILITY, ends[p]),
                     xytext=(INITIAL_DURABILITY + 2, y), textcoords="data",
                     va="center", fontsize=10, color=INK)
    ax1.set_xlim(0, INITIAL_DURABILITY)
    ax1.set_ylim(0, ymax * 1.08)
    ax1.set_xlabel("Blocks mined", color=INK, fontsize=11)
    ax1.set_ylabel("Diamonds collected (mean over maps)", color=INK, fontsize=11)
    ax1.set_title("(a) Diamonds collected vs. durability used", color=INK, fontsize=12, loc="left")
    ax1.grid(axis="y", color=GRID, linewidth=0.8)
    ax1.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 0.9), fontsize=10,
               labelcolor=INK)  # sits just below the "total on map" line
    style(ax1)

    # (b) distribution of % of each map's diamonds found
    data = [[r["recovery_pct"] for r in results if r["policy"] == p] for p in POLICIES]
    ypos = np.arange(len(POLICIES))[::-1]  # first policy on top
    bp = ax2.boxplot(data, positions=ypos, vert=False, widths=0.5, patch_artist=True,
                     showfliers=False, medianprops={"color": INK, "linewidth": 1.5},
                     whiskerprops={"color": AXIS}, capprops={"color": AXIS})
    rng = np.random.default_rng(0)
    for box, p, vals, y in zip(bp["boxes"], POLICIES, data, ypos):
        box.set_facecolor(COLORS[p] + "40")  # translucent fill
        box.set_edgecolor(COLORS[p])
        box.set_linewidth(1.5)
        ax2.scatter(vals, y + rng.uniform(-0.17, 0.17, len(vals)), s=9, color=COLORS[p],
                    alpha=0.55, linewidths=0, zorder=3)
        m = np.mean(vals)
        ax2.plot(m, y, marker="D", markersize=7, color="white",
                 markeredgecolor=INK, markeredgewidth=1.3, zorder=4)
    ax2.set_yticks(ypos, [LABELS[p] for p in POLICIES], color=INK, fontsize=10)
    ax2.set_xlim(0, 104)
    ax2.set_xlabel("Diamonds found (% of those on the map)", color=INK, fontsize=11)
    ax2.set_title("(b) Diamonds found on each map", color=INK,
                  fontsize=12, loc="left")
    ax2.grid(axis="x", color=GRID, linewidth=0.8)
    style(ax2)

    fig.tight_layout()
    fig.savefig(path_png, dpi=200)
    fig.savefig(path_png.replace(".png", ".pdf"))  # vector version for LaTeX
    print("saved", path_png, "and .pdf")


def plot_column(results, total, out_dir):
    """The same two panels as plot(), but as two separate figures sized for ONE
    column of a two-column paper (3.4 in wide, 8 pt text), so each can float
    right where it is referenced."""
    set_paper_font()
    plt.rcParams.update({"font.size": 8})
    width = 3.4  # inches, typical column width

    # --- curves: mean diamonds collected vs blocks mined
    fig, ax = plt.subplots(figsize=(width, 2.5), facecolor="white")
    blocks = np.arange(INITIAL_DURABILITY + 1)
    ends = {}
    for p in POLICIES:
        curves = np.array([r["curve"] for r in results if r["policy"] == p], dtype=float)
        mean = curves.mean(axis=0)
        ax.plot(blocks, mean, color=COLORS[p], linewidth=1.8 if p == "forward_search" else 1.4,
                label=SHORT[p], zorder=3)
        ends[p] = mean[-1]
    ax.axhline(total, color=INK_2, linestyle="--", linewidth=1, zorder=2)
    ends["total"] = total
    placed = []
    for p in sorted(ends, key=lambda q: ends[q]):  # end labels, nudged apart
        y = ends[p]
        for py in placed:
            if abs(y - py) < 0.075 * total:
                y = py + 0.075 * total
        placed.append(y)
        name = "Total" if p == "total" else SHORT[p].replace("Fully observable", "Fully obs.")
        ax.annotate(f"{name} {ends[p]:.1f}", xy=(INITIAL_DURABILITY, ends[p]),
                    xytext=(INITIAL_DURABILITY + 2, y), textcoords="data",
                    va="center", fontsize=6.5, color=INK)
    ax.set_xlim(0, INITIAL_DURABILITY)
    ax.set_ylim(0, total * 1.08)
    ax.set_xlabel("Blocks mined", color=INK)
    ax.set_ylabel("Diamonds collected", color=INK)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 0.92), fontsize=7,
              labelcolor=INK, handlelength=1.5)
    style(ax)
    fig.tight_layout(pad=0.3)
    path = os.path.join(out_dir, "policy_curves.pdf")
    fig.savefig(path, bbox_inches="tight", pad_inches=0.02)
    fig.savefig(path.replace(".pdf", ".png"), dpi=300, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print("saved", path, "and .png")

    # --- per-map recovery
    fig, ax = plt.subplots(figsize=(width, 2.3), facecolor="white")
    data = [[r["recovery_pct"] for r in results if r["policy"] == p] for p in POLICIES]
    ypos = np.arange(len(POLICIES))[::-1]
    bp = ax.boxplot(data, positions=ypos, vert=False, widths=0.55, patch_artist=True,
                    showfliers=False, medianprops={"color": INK, "linewidth": 1.2},
                    whiskerprops={"color": AXIS, "linewidth": 0.8},
                    capprops={"color": AXIS, "linewidth": 0.8})
    rng = np.random.default_rng(0)
    for box, p, vals, y in zip(bp["boxes"], POLICIES, data, ypos):
        box.set_facecolor(COLORS[p] + "40")
        box.set_edgecolor(COLORS[p])
        box.set_linewidth(1.1)
        ax.scatter(vals, y + rng.uniform(-0.18, 0.18, len(vals)), s=4, color=COLORS[p],
                   alpha=0.55, linewidths=0, zorder=3)
        ax.plot(np.mean(vals), y, marker="D", markersize=4.5, color="white",
                markeredgecolor=INK, markeredgewidth=1, zorder=4)
    ax.set_yticks(ypos, [SHORT[p] for p in POLICIES], color=INK)
    ax.set_xlim(0, 104)
    ax.set_xlabel("Diamonds found (% of those on the map)", color=INK)
    ax.grid(axis="x", color=GRID, linewidth=0.6)
    style(ax)
    fig.tight_layout(pad=0.3)
    path = os.path.join(out_dir, "policy_recovery.pdf")
    fig.savefig(path, bbox_inches="tight", pad_inches=0.02)
    fig.savefig(path.replace(".pdf", ".png"), dpi=300, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print("saved", path, "and .png")


# ------------------------------------------------------------------ main

def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--maps", type=int, default=100, help="number of maps (default 100)")
    parser.add_argument("--workers", type=int, default=os.cpu_count(),
                        help="parallel processes (default: all CPU cores)")
    args = parser.parse_args()

    os.makedirs(RESULTS, exist_ok=True)
    maps, skipped = make_maps(args.maps)
    print(f"{len(maps)} maps (skipped {skipped} RNG seeds that crash seed_creator)")
    jobs = [(s, w, p) for s, w in maps for p in POLICIES]
    print(f"Running {len(jobs)} episodes on {args.workers} processes...")

    results = []
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i, r in enumerate(pool.map(run_episode, jobs), 1):
            results.append(r)
            if i % 100 == 0 or i == len(jobs):
                print(f"  {i}/{len(jobs)} done", flush=True)
    print(f"done in {time.perf_counter() - start:.0f}s")

    with open(os.path.join(RESULTS, "policy_comparison_runs.csv"), "w", newline="") as f:
        rows = [{k: v for k, v in r.items() if k != "curve"} for r in results]
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("saved", os.path.join(RESULTS, "policy_comparison_runs.csv"))

    summary = compute_summary(results)
    print_summary(summary, len(maps))
    write_latex(summary, len(maps), os.path.join(RESULTS, "policy_comparison_table.tex"))
    plot(results, len(maps), os.path.join(RESULTS, "policy_comparison.png"), summary["total"][0])
    plot_column(results, summary["total"][0], RESULTS)  # two-column paper versions


if __name__ == "__main__":
    main()
