"""
Runs our forward search with different discount factors on the same 100 maps.

Run from the repo root: python experiments/discount_experiment.py
Outputs go to results/discount/.
"""

import argparse
import ast
import csv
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
DEFAULT_GAMMAS = [0.0, 0.5, 0.8, 0.9, 0.95, 0.99]

HERE = os.path.dirname(os.path.abspath(__file__))  # experiments/
ROOT = os.path.dirname(HERE)                        # repo root


# ------------------------------------------------------------------ load model

RESULTS = os.path.join(ROOT, "results", "discount")  # all outputs go here


def load_model(path=os.path.join(ROOT, "final_project.py")):
    """Loads just the functions from final_project.py (skips the animation)."""
    with open(path) as f:
        tree = ast.parse(f.read())
    keep = [n for n in tree.body
            if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef))]
    namespace = {}
    exec(compile(ast.Module(body=keep, type_ignores=[]), path, "exec"), namespace)
    return SimpleNamespace(**namespace)


M = load_model()


# ------------------------------------------------------------------ planning

def action_value(a, state, H, gamma):
    """Q value of action a with H steps of lookahead."""
    R = M.reward(a, state)
    if H == 1:
        return R  # leaves: U = 0
    return R + gamma * sum(
        future["probability"] * forward_search(future, H - 1, gamma)
        for future in M.get_possible_futures(a, state)
    )


def forward_search(state, H, gamma):
    """Best Q value over the available actions."""
    if H == 0 or state["durability"] <= 0:
        return 0
    return max((action_value(a, state, H, gamma) for a in M.get_avail_actions(state)),
               default=0)


# ------------------------------------------------------------------ maps

def make_maps(num_maps):
    """Makes maps from seeds 0, 1, 2, ..., skipping seeds that crash seed_creator."""
    maps = []
    seed_id = 0
    while len(maps) < num_maps:
        np.random.seed(seed_id)
        try:
            m = M.seed_creator(ROWS, COLUMNS)
        except IndexError:
            m = None  # known edge bug in seed_creator
        if m is not None and np.isin(m, [0, 1]).all():
            m[0, 0] = -1  # start block is already mined
            maps.append((seed_id, m))
        seed_id += 1
    return maps


# ------------------------------------------------------------------ simulation

def run_episode(job):
    """Runs one episode and returns the stats."""
    seed_id, original_map, gamma, depth = job
    seed = original_map.copy()
    state = {"xpos": 0, "ypos": 0, "durability": INITIAL_DURABILITY,
             "belief": M.initialize_belief(ROWS, COLUMNS), "probability": 1.0}
    state = M.update_belief(state, seed)

    diamonds = 0
    actions = 0
    start = time.perf_counter()
    while state["durability"] > 0 and actions < ROWS * COLUMNS:
        avail = M.get_avail_actions(state)
        if not avail:
            break
        actions += 1
        Q = [action_value(a, state, depth, gamma) for a in avail]
        a = avail[int(np.argmax(Q))]

        dx, dy = [(0, 1), (1, 0), (0, -1), (-1, 0)][a % 4]
        x, y = state["xpos"] + dx, state["ypos"] + dy
        if a <= 3:  # mine action
            if seed[x, y] == 1:
                diamonds += 1
            seed[x, y] = -1
            state["durability"] -= 1
        state["xpos"], state["ypos"] = x, y
        state = M.update_belief(state, seed)

    available = int(np.count_nonzero(original_map == 1))
    blocks_mined = INITIAL_DURABILITY - state["durability"]
    return {
        "map_seed": seed_id,
        "gamma": gamma,
        "depth": depth,
        "available_diamonds": available,
        "diamonds": diamonds,
        "pct_found": 100 * diamonds / available if available else np.nan,
        "actions": actions,
        "blocks_mined": blocks_mined,
        "moves": actions - blocks_mined,
        "runtime_s": round(time.perf_counter() - start, 2),
    }


# ------------------------------------------------------------------ reporting

def summarize(results, gammas):
    def mean(values):
        v = np.array(values, dtype=float)
        return v[~np.isnan(v)].mean()

    print()
    header = f"{'gamma':>6} | {'diamonds':>8} | {'% found':>8} | {'blocks mined':>12} | {'moves':>6}"
    print(header)
    print("-" * len(header))
    summary = []
    for g in gammas:
        rows = [r for r in results if r["gamma"] == g]
        stats = {k: mean([r[k] for r in rows])
                 for k in ("diamonds", "pct_found", "blocks_mined", "moves")}
        summary.append((g, stats))
        print(f"{g:>6} | {stats['diamonds']:8.2f} | {stats['pct_found']:8.1f} | "
              f"{stats['blocks_mined']:12.1f} | {stats['moves']:6.1f}")
    print("\n(means over", len(results) // len(gammas), "maps)")
    return summary


def plot(summary, depth, num_maps, path):
    gammas = [g for g, _ in summary]
    means = [s["pct_found"] for _, s in summary]

    # match the paper's LaTeX font (Computer Modern, bundled with matplotlib)
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["cmr10"],
        "mathtext.fontset": "cm",
        "axes.formatter.use_mathtext": True,
        "axes.unicode_minus": False,
    })

    plt.rcParams.update({"font.size": 8})

    # evenly spaced positions so values bunched near 1 (0.9, 0.95, 0.99) stay readable
    # styled to match the reward sensitivity plots: one column wide, title on the left
    xs = np.arange(len(gammas))
    fig, ax = plt.subplots(figsize=(3.4, 2.3), facecolor="white")
    ax.plot(xs, means, color="#257de0", linewidth=1.5, marker="o", markersize=3.5)
    ax.set_xlabel("Discount factor $\\gamma$", color="#191919")
    ax.set_ylabel("Available diamonds found (%)", color="#191919")
    ax.set_title("Effect of discount factor", color="#191919", loc="left", fontsize=9)
    ax.set_xticks(xs, [f"{g:g}" for g in gammas])
    ax.set_ylim(0, 100)
    ax.tick_params(colors="#333333")
    ax.grid(axis="y", color="#e5e5e5", linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#999999")
    fig.tight_layout(pad=0.3)
    fig.savefig(path, dpi=300, bbox_inches="tight", pad_inches=0.02)
    print("saved plot to", path)


# ------------------------------------------------------------------ main

def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--maps", type=int, default=100, help="number of maps (default 100)")
    parser.add_argument("--depth", type=int, default=3, help="search depth (default 3)")
    parser.add_argument("--gammas", type=float, nargs="+", default=DEFAULT_GAMMAS)
    parser.add_argument("--workers", type=int, default=os.cpu_count(),
                        help="parallel processes (default: all CPU cores)")
    args = parser.parse_args()

    maps = make_maps(args.maps)
    print(f"Maps (RNG seeds): {[s for s, _ in maps]}")
    jobs = [(s, m, g, args.depth) for s, m in maps for g in args.gammas]
    print(f"Running {len(jobs)} episodes ({len(maps)} maps x {len(args.gammas)} gammas, "
          f"depth {args.depth}) on {args.workers} processes...")

    results = []
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i, r in enumerate(pool.map(run_episode, jobs), 1):
            results.append(r)
            print(f"  [{i}/{len(jobs)}] map {r['map_seed']:>3}  gamma {r['gamma']:<5} "
                  f"diamonds {r['diamonds']}/{r['available_diamonds']}  ({r['runtime_s']}s)",
                  flush=True)
    print(f"done in {time.perf_counter() - start:.0f}s")

    os.makedirs(RESULTS, exist_ok=True)
    csv_path = os.path.join(RESULTS, "discount_results.csv")
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    print("saved results to", csv_path)

    summary = summarize(results, args.gammas)
    plot(summary, args.depth, len(maps), os.path.join(RESULTS, "discount_results.png"))


if __name__ == "__main__":
    main()
