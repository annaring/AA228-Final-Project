"""
Discount factor experiment: runs the forward-search miner with different
discount factors (gamma) on the same set of maps and compares the results.

The model (seed_creator, reward, get_possible_futures, ...) is loaded straight
from final_project.py, so any fix made there is picked up here automatically.
Only the function definitions are loaded -- the simulation/animation code at the
bottom of final_project.py does NOT run.

Usage:
    python discount_experiment.py                         # defaults below
    python discount_experiment.py --maps 50 --depth 3
    python discount_experiment.py --gammas 0 0.5 0.9 0.99

Outputs:
    discount_results.csv   one row per (map, gamma) run
    discount_results.png   % of available diamonds found vs gamma (mean +/- SE)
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

HERE = os.path.dirname(os.path.abspath(__file__))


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


# ------------------------------------------------------------------ planning

def action_value(a, state, H, gamma):
    """Q(state, a) with H steps of lookahead (same as the nested loops in final_project.py)."""
    R = M.reward(a, state)
    if H == 1:
        return R  # leaves: U = 0
    return R + gamma * sum(
        future["probability"] * forward_search(future, H - 1, gamma)
        for future in M.get_possible_futures(a, state)
    )


def forward_search(state, H, gamma):
    """U(state) = max over available actions of Q(state, a)."""
    if H == 0 or state["durability"] <= 0:
        return 0
    return max((action_value(a, state, H, gamma) for a in M.get_avail_actions(state)),
               default=0)


# ------------------------------------------------------------------ maps

def make_maps(num_maps):
    """
    Generate maps from RNG seeds 0, 1, 2, ... -- the same scheme as
    Mine_depth_experimentVS.py, so map IDs match across experiments.
    Seeds that hit the generator's edge bug are skipped.
    """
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
    """Run one full episode on one map with one gamma. Returns a results dict."""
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
    def mean_se(values):
        v = np.array(values, dtype=float)
        v = v[~np.isnan(v)]
        se = v.std(ddof=1) / np.sqrt(len(v)) if len(v) > 1 else 0.0
        return v.mean(), se

    print()
    header = f"{'gamma':>6} | {'diamonds':>13} | {'% found':>13} | {'blocks mined':>13} | {'moves':>13}"
    print(header)
    print("-" * len(header))
    summary = []
    for g in gammas:
        rows = [r for r in results if r["gamma"] == g]
        stats = {k: mean_se([r[k] for r in rows])
                 for k in ("diamonds", "pct_found", "blocks_mined", "moves")}
        summary.append((g, stats))
        print(f"{g:>6} | " + " | ".join(f"{m:6.2f} ± {s:4.2f}" for m, s in stats.values()))
    print("\n(mean ± standard error over", len(results) // len(gammas), "maps)")
    return summary


def plot(summary, depth, num_maps, path):
    gammas = [g for g, _ in summary]
    means = [s["pct_found"][0] for _, s in summary]
    ses = [s["pct_found"][1] for _, s in summary]

    # evenly spaced positions so values bunched near 1 (0.9, 0.95, 0.99) stay readable
    xs = np.arange(len(gammas))
    fig, ax = plt.subplots(figsize=(6, 4), facecolor="white")
    ax.errorbar(xs, means, yerr=ses, color="#257de0", linewidth=2,
                marker="o", markersize=8, capsize=4, elinewidth=1.5)
    ax.set_xlabel("Discount factor $\\gamma$", color="#191919")
    ax.set_ylabel("Available diamonds found (%)", color="#191919")
    ax.set_title(f"Effect of discount factor (depth {depth}, {num_maps} maps)",
                 color="#191919")
    ax.set_xticks(xs, [f"{g:g}" for g in gammas])
    ax.tick_params(colors="#666666")
    ax.grid(axis="y", color="#e5e5e5", linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#999999")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    print("saved plot to", path)


# ------------------------------------------------------------------ main

def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--maps", type=int, default=20, help="number of maps (default 20)")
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

    csv_path = os.path.join(HERE, "discount_results.csv")
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    print("saved results to", csv_path)

    summary = summarize(results, args.gammas)
    plot(summary, args.depth, len(maps), os.path.join(HERE, "discount_results.png"))


if __name__ == "__main__":
    main()
