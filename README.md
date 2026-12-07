# MINE over Matter

AA228 final project. A miner on a 16×16 grid of stone and diamond ore can only see the blocks next to it, so we model diamond mining as a POMDP and choose actions with depth-limited forward search over a belief state.

**Read the full report: [report.pdf](report.pdf)**, which covers the problem formulation, method, and all results.

## Setup

```bash
pip install -r requirements.txt
```

## Repository layout

```
final_project.py        the model (map generator, belief update, rewards, forward
                        search) plus an animated example run
experiments/            one script per experiment; run them from the repo root
results/                outputs, one folder per experiment
```

Run the animated simulation:

```bash
python final_project.py
```

## Experiments

Run any experiment from the repo root, e.g. `python experiments/policy_comparison.py`.
Results are saved in `results/`.

- `policy_comparison.py`: compares our policy to random, greedy, and fully observable
- `Mine_depth_experimentVS.py`: tests search depths 1–5 on 5 maps
- `depth_sweep_100maps.py`: same depth test on 100 maps (not in the report)
- `discount_experiment.py`: tests different discount factors
- `reward_study.py`: tests different reward values

`greedy_comparison.py`, `randomPOLICYtest.py`, and `optimalVSnonoptimal.py` are earlier
one-on-one comparisons that `policy_comparison.py` now covers.

