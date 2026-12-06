"""
Greedy vs. forward search: runs both policies on the same maps and compares them.

  forward_search  our policy: depth-3 forward search, gamma = 0.95
                  (same as the main loop in final_project.py)
  greedy          baseline: picks the action with the highest *immediate*
                  expected reward (no lookahead). Ties are broken uniformly at
                  random -- with first-index ties, greedy gets stuck walking back
                  and forth between two mined blocks (it is identical to
                  forward search with gamma = 0).

The model (seed_creator, reward, get_possible_futures, ...) is loaded straight
from final_project.py, so fixes made there are picked up automatically. Only
the function definitions are loaded -- the simulation/animation code does NOT run.

Maps use RNG seeds 0, 1, 2, ... (skipping seeds that crash seed_creator), the
same scheme as optimalVSnonoptimal.py, so the maps match that experiment.

Usage:
    python greedy_comparison.py               # 100 maps
    python greedy_comparison.py --maps 20

Outputs:
    results/greedy_comparison_runs.csv     one row per (map, policy) run
    results/greedy_comparison_paired.csv   one row per map, both policies side by side
    results/greedy_comparison.png          cumulative diamonds vs. blocks mined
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
POLICIES = ["forward_search", "greedy"]
LABELS = {"forward_search": "Forward search (depth 3)", "greedy": "Greedy"}
COLORS = {"forward_search": "#257de0", "greedy": "#f47230"}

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


# ------------------------------------------------------------------ policies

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


def choose_forward_search(state, avail, rng):
    Q = [action_value(a, state, DEPTH) for a in avail]
    return avail[int(np.argmax(Q))]  # ties -> first action, as in final_project.py


def choose_greedy(state, avail, rng):
    R = np.array([M.reward(a, state) for a in avail])
    best = np.flatnonzero(np.isclose(R, R.max()))
    return avail[int(rng.choice(best))]  # ties -> random


CHOOSERS = {"forward_search": choose_forward_search, "greedy": choose_greedy}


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
    rng = np.random.default_rng(rng_seed)  # only used by greedy's tie-breaking
    seed = world.copy()
    state = {"xpos": 0, "ypos": 0, "durability": INITIAL_DURABILITY,
             "belief": M.initialize_belief(ROWS, COLUMNS), "probability": 1.0}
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

        dx, dy = [(0, 1), (1, 0), (0, -1), (-1, 0)][a % 4]
        x, y = state["xpos"] + dx, state["ypos"] + dy
        if a <= 3:  # mine action
            if seed[x, y] == 1:
                diamonds += 1
            seed[x, y] = -1
            state["durability"] -= 1
            curve.append(diamonds)
        state["xpos"], state["ypos"] = x, y
        state = M.update_belief(state, seed)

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
        "hit_action_limit": actions >= ROWS * COLUMNS,
        "runtime_s": round(time.perf_counter() - start, 3),
        "curve": curve,
    }


# ------------------------------------------------------------------ reporting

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


def write_csv(path, rows):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("saved", path)


def report(results):
    metrics = ["diamonds", "recovery_pct", "blocks_mined", "move_actions",
               "diamonds_per_block", "hit_action_limit"]
    print()
    header = f"{'metric':>20} | " + " | ".join(f"{LABELS[p]:>26}" for p in POLICIES)
    print(header)
    print("-" * len(header))
    for metric in metrics:
        cells = []
        for p in POLICIES:
            m, se = mean_se([r[metric] for r in results if r["policy"] == p])
            cells.append(f"{m:17.3f} ± {se:6.3f}")
        print(f"{metric:>20} | " + " | ".join(cells))

    # paired comparison on diamonds (same map, both policies)
    by_map = {}
    for r in results:
        by_map.setdefault(r["rng_seed"], {})[r["policy"]] = r
    diffs = [m["forward_search"]["diamonds"] - m["greedy"]["diamonds"] for m in by_map.values()]
    wins = sum(d > 0 for d in diffs)
    ties = sum(d == 0 for d in diffs)
    losses = sum(d < 0 for d in diffs)
    d_mean, d_se = mean_se(diffs)
    print(f"\nPaired difference in diamonds (forward search - greedy), {len(diffs)} maps:")
    print(f"  mean {d_mean:.2f} ± {d_se:.2f} (SE), 95% CI [{d_mean - 1.96*d_se:.2f}, {d_mean + 1.96*d_se:.2f}]")
    print(f"  forward search better on {wins} maps, tied on {ties}, worse on {losses}")
    print(f"  sign test p = {sign_test_p(wins, losses):.2g}")
    print("(values are mean ± standard error over maps)")

    paired = []
    for rng_seed, m in by_map.items():
        row = {"rng_seed": rng_seed, "available_diamonds": m["greedy"]["available_diamonds"]}
        for p in POLICIES:
            row.update({f"{p}_{k}": m[p][k] for k in metrics})
        row["diamond_difference"] = m["forward_search"]["diamonds"] - m["greedy"]["diamonds"]
        paired.append(row)
    return paired


def plot(results, path):
    blocks = np.arange(INITIAL_DURABILITY + 1)
    fig, ax = plt.subplots(figsize=(6.5, 4), facecolor="white")
    for p in POLICIES:
        curves = np.array([r["curve"] for r in results if r["policy"] == p], dtype=float)
        mean = curves.mean(axis=0)
        se = curves.std(axis=0, ddof=1) / np.sqrt(len(curves))
        ax.fill_between(blocks, mean - se, mean + se, color=COLORS[p], alpha=0.2, linewidth=0)
        ax.plot(blocks, mean, color=COLORS[p], linewidth=2, label=LABELS[p])
        ax.annotate(f"{LABELS[p]}: {mean[-1]:.1f}", xy=(blocks[-1], mean[-1]),
                    xytext=(-6, 8), textcoords="offset points", ha="right",
                    color="#191919", fontsize=9)
    ax.set_xlabel("Blocks mined", color="#191919")
    ax.set_ylabel("Diamonds collected (mean)", color="#191919")
    ax.set_title(f"Greedy vs. forward search ({len(results) // len(POLICIES)} maps)",
                 color="#191919")
    ax.set_xlim(0, INITIAL_DURABILITY)
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, loc="upper left", labelcolor="#191919")
    ax.tick_params(colors="#666666")
    ax.grid(axis="y", color="#e5e5e5", linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#999999")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    print("saved", path)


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
            if i % 20 == 0 or i == len(jobs):
                print(f"  {i}/{len(jobs)} done", flush=True)
    print(f"done in {time.perf_counter() - start:.0f}s")

    write_csv(os.path.join(RESULTS, "greedy_comparison_runs.csv"),
              [{k: v for k, v in r.items() if k != "curve"} for r in results])
    paired = report(results)
    write_csv(os.path.join(RESULTS, "greedy_comparison_paired.csv"), paired)
    plot(results, os.path.join(RESULTS, "greedy_comparison.png"))


if __name__ == "__main__":
    main()
