"""
Search depth sweep (H = 1 to 5) on all 100 maps
Same as Mine_depth_experimentVS.py, but that only uses 5 maps
Results not discussed in the report since the results matched the 5 map sweep

Run from the repo root: python experiments/depth_sweep_100maps.py
Outputs go to results/depth/100_maps/.
"""

import argparse
import csv
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import discount_experiment as D  # same folder: planner, map generation, episode loop

GAMMA = 0.95
RESULTS = os.path.join(D.ROOT, "results", "depth", "100_maps")


def sign_test_p(wins, losses):
    """Two-sided sign test p-value (ties dropped)"""
    n = wins + losses
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(wins, losses) + 1)) / 2 ** n)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--maps", type=int, default=100)
    parser.add_argument("--depths", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    args = parser.parse_args()

    os.makedirs(RESULTS, exist_ok=True)
    maps = D.make_maps(args.maps)
    # deepest first, so the slow runs start immediately
    jobs = [(s, m, GAMMA, H) for H in sorted(args.depths, reverse=True) for s, m in maps]
    print(f"Running {len(jobs)} episodes ({len(maps)} maps x depths {args.depths}) "
          f"on {args.workers} processes...", flush=True)
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(D.run_episode, jobs))
    print(f"done in {time.perf_counter() - start:.0f}s")

    with open(os.path.join(RESULTS, "depth_100maps_runs.csv"), "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)

    by = {}
    for r in results:
        by.setdefault(r["depth"], {})[r["map_seed"]] = r
    summary = []
    for H in sorted(by):
        rs = list(by[H].values())
        row = {
            "depth": H,
            "maps": len(rs),
            "diamonds": round(np.mean([r["diamonds"] for r in rs]), 2),
            "pct_found": round(np.mean([r["pct_found"] for r in rs]), 1),
            "moves": round(np.mean([r["moves"] for r in rs]), 1),
            "ms_per_decision": round(1000 * np.mean([r["runtime_s"] / r["actions"] for r in rs]), 2),
            "s_per_episode": round(np.mean([r["runtime_s"] for r in rs]), 2),
        }
        if 3 in by and H != 3:
            d = [by[3][m]["diamonds"] - by[H][m]["diamonds"] for m in by[3]]
            wins, losses = sum(x > 0 for x in d), sum(x < 0 for x in d)
            row.update({"depth3_minus_this": round(np.mean(d), 2), "depth3_better_maps": wins,
                        "depth3_worse_maps": losses, "sign_test_p": f"{sign_test_p(wins, losses):.2g}"})
        summary.append(row)
        print(row)

    fields = list(dict.fromkeys(k for row in summary for k in row))
    with open(os.path.join(RESULTS, "depth_100maps_summary.csv"), "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(summary)
    print("saved results to", RESULTS)


if __name__ == "__main__":
    main()
