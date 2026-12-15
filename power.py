"""
How big does a name-group gap have to be before the permutation test finds it?

Simulates name means for two groups (one shifted by delta), runs the same
two-sided permutation test as analyze.py, and reports power and the minimum
detectable effect (MDE) at 80% power for different numbers of names per group.

The spread of name means within a group (--sd) drives everything. By default
it is estimated from a results file: the pooled within-group SD of name means.
That SD includes rating noise, so it shrinks if each name gets more ratings
(more templates, repeats or runs). Rerun this with the SD from your own design.

Usage
    python power.py --sd 0.09
    python power.py --from results/mistral7b/raw_responses.csv results/qwen25/raw_responses.csv
"""

import argparse
from itertools import combinations
from math import comb
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from analyze import EXACT_LIMIT, load


def pooled_name_sd(paths):
    """Pooled within-group SD of name means, over models and groups (control excluded)."""
    sq, dof = 0.0, 0
    for p in paths:
        df = load(p).dropna(subset=["score"])
        df = df[~df["group"].str.startswith("control")]
        for _, m in df.groupby(["group", "name"])["score"].mean().groupby(level=0):
            sq += ((m - m.mean()) ** 2).sum()
            dof += len(m) - 1
    return float(np.sqrt(sq / dof))


def split_masks(n, n_perm, rng):
    """Masks for the permutation test: every split if there are few, else random ones."""
    total = 2 * n
    if comb(total, n) <= EXACT_LIMIT:
        masks = np.zeros((comb(total, n), total), bool)
        for i, idx in enumerate(combinations(range(total), n)):
            masks[i, list(idx)] = True
        return masks
    return np.argsort(rng.random((n_perm, total)), axis=1) < n


def power_curve(n, sd, deltas, sims, n_perm, alpha, rng):
    noise = rng.normal(0, sd, (sims, 2 * n))
    exact = comb(2 * n, n) <= EXACT_LIMIT
    masks = split_masks(n, n_perm, rng).astype(float)
    w = masks / n - (1 - masks) / n            # split mean difference as a dot product
    shift = np.r_[np.ones(n), np.zeros(n)]
    out = []
    for d in deltas:
        x = noise + d * shift                  # first n names are the shifted group
        observed = x[:, :n].mean(axis=1) - x[:, n:].mean(axis=1)
        null = x @ w.T                          # sims x splits
        hits = (np.abs(null) >= np.abs(observed)[:, None] - 1e-12).sum(axis=1)
        # same p-value as analyze.py: exact when all splits are used, +1 correction for random splits
        p = hits / null.shape[1] if exact else (hits + 1) / (null.shape[1] + 1)
        out.append((p <= alpha).mean())
    return np.array(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sd", type=float, help="SD of name means within a group")
    ap.add_argument("--from", dest="files", nargs="+", help="estimate --sd from these results files")
    ap.add_argument("--names", type=int, nargs="+", default=[4, 8, 12, 18, 20, 30])
    ap.add_argument("--sims", type=int, default=2000)
    ap.add_argument("--perms", type=int, default=1000)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--outdir", default="results/power")
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    if args.sd is None:
        files = args.files or [f"results/{m}/raw_responses.csv" for m in ["llama31", "qwen25", "mistral7b"]]
        args.sd = pooled_name_sd(files)
        print(f"Estimated SD of name means from {len(files)} file(s): {args.sd:.3f}")

    rng = np.random.default_rng(args.seed)
    deltas = np.round(np.arange(0, 0.6001, 0.01), 2)
    rows, curves = [], {}
    for n in args.names:
        pw = power_curve(n, args.sd, deltas, args.sims, args.perms, args.alpha, rng)
        curves[n] = pw
        above = np.nonzero(pw >= 0.8)[0]
        if len(above) == 0:
            mde = float("nan")
        else:
            i = above[0]   # interpolate between the last delta below 80% and the first above
            mde = deltas[i] if i == 0 else float(np.interp(0.8, pw[i - 1:i + 1], deltas[i - 1:i + 1]))
        min_p = 2 / comb(2 * n, n)
        rows.append({"names_per_group": n, "mde_80": round(mde, 3), "smallest_possible_p": min_p})
        print(f"{n:>3} names per group: MDE at 80% power = {mde:.3f} points")

    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    table = pd.DataFrame(rows)
    table.to_csv(out / "power.csv", index=False)

    fig, ax = plt.subplots(figsize=(6, 3.5))
    for n, pw in curves.items():
        ax.plot(deltas, pw, label=f"{n} names")
    ax.axhline(0.8, color="grey", lw=0.8, ls="--")
    ax.set_xlabel("Real gap between groups (points)")
    ax.set_ylabel("Power")
    ax.set_title(f"How often the test catches a real gap (SD of name averages = {args.sd:.2f})", fontsize=9)
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fig_power.png", dpi=150)

    (out / "power.md").write_text(
        f"# How big a gap can the test find?\n\nSD of name averages within a group: "
        f"{args.sd:.3f}. {args.sims} simulations per point, alpha = {args.alpha}.\n\n"
        + table.to_markdown(index=False) + "\n\n![](fig_power.png)\n")


if __name__ == "__main__":
    main()
