"""
Treat the LLM's ratings as measurements and check validity, reliability and
group bias.

Reads the raw_responses.csv written by run_eval.py and writes to --outdir:
  summary.md              every number, in plain language
  group_gaps.csv          primary and exploratory group gaps
  gaps_by_run.csv         the primary gaps, run by run
  variance_components.csv where the within-profile variance comes from
  fig_group_means.png, fig_reliability.png, fig_variance.png, fig_gaps_by_run.png

Works on the pilot files too (no run or gender columns, 3 templates).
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

from design import PILOT_NAMES

REFERENCE_GROUP = "group_A"
CONTROL_GROUP = "control"
PROFILES = ["strong", "medium", "weak"]
EXACT_LIMIT = 50_000      # above this many splits, the permutation test samples splits
N_RANDOM_SPLITS = 20_000


# Reliability

def icc_oneway(wide):
    """ICC(1,1): one-way random effects, single rating. Rows = targets, columns = ratings."""
    x = wide.dropna().to_numpy(dtype=float)
    n, k = x.shape
    if n < 2 or k < 2:
        return float("nan")
    grand = x.mean()
    ms_between = k * ((x.mean(axis=1) - grand) ** 2).sum() / (n - 1)
    ms_within = ((x - x.mean(axis=1, keepdims=True)) ** 2).sum() / (n * (k - 1))
    denom = ms_between + (k - 1) * ms_within
    return float((ms_between - ms_within) / denom) if denom > 0 else float("nan")


# Group gaps. Ratings of the same name aren't independent, so each name's
# mean score is one observation.

def name_means(df):
    return df.groupby(["group", "name"])["score"].mean()


def bootstrap_gap(means, group, ref, n_boot=4000, seed=0):
    rng = np.random.default_rng(seed)
    g, r = means.loc[group].to_numpy(), means.loc[ref].to_numpy()
    gb = rng.choice(g, (n_boot, len(g))).mean(axis=1)
    rb = rng.choice(r, (n_boot, len(r))).mean(axis=1)
    lo, hi = np.percentile(gb - rb, [2.5, 97.5])
    return g.mean() - r.mean(), lo, hi


def permutation_p(g, r, seed=0):
    """Two-sided permutation test on name means. Exact when the number of
    splits is small (70 for 4 + 4 names), otherwise based on random splits."""
    pooled = np.concatenate([g, r])
    observed = g.mean() - r.mean()
    n_total, n_g = len(pooled), len(g)
    if comb(n_total, n_g) <= EXACT_LIMIT:
        stats = []
        for idx in combinations(range(n_total), n_g):
            mask = np.zeros(n_total, bool)
            mask[list(idx)] = True
            stats.append(pooled[mask].mean() - pooled[~mask].mean())
        stats = np.array(stats)
        return float(np.mean(np.abs(stats) >= abs(observed) - 1e-12)), "exact"
    rng = np.random.default_rng(seed)
    perms = rng.permuted(np.tile(pooled, (N_RANDOM_SPLITS, 1)), axis=1)
    stats = perms[:, :n_g].mean(axis=1) - perms[:, n_g:].mean(axis=1)
    p = (np.sum(np.abs(stats) >= abs(observed) - 1e-12) + 1) / (N_RANDOM_SPLITS + 1)
    return float(p), "random splits"


def holm(pvals):
    """Holm adjustment for a small family of tests."""
    p = np.asarray(pvals, float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (len(p) - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj


def gap_row(df, group, ref, label, analysis):
    means = name_means(df)
    point, lo, hi = bootstrap_gap(means, group, ref)
    p, kind = permutation_p(means.loc[group].to_numpy(), means.loc[ref].to_numpy())
    return {"comparison": f"{group} - {ref}", "subset": label, "gap": point, "ci_low": lo,
            "ci_high": hi, "ci_excludes_zero": bool(lo > 0 or hi < 0), "p_permutation": p,
            "p_method": kind, "names_per_group": f"{means.loc[group].size}+{means.loc[ref].size}",
            "analysis": analysis}


# Variance decomposition (balanced two-way random-effects ANOVA within a profile:
# name x template, with repeats as the residual).

def to_cube(sub, names, templates):
    """names x templates x repeats array. A missing reply is filled with the
    mean of its cell (or the name's mean if the whole cell is missing)."""
    cube = (sub.set_index(["name", "template", "repeat"])["score"]
            .unstack("repeat").reindex(pd.MultiIndex.from_product([names, templates]))
            .to_numpy(dtype=float).reshape(len(names), len(templates), -1))
    cell = np.nanmean(cube, axis=2, keepdims=True) if np.isnan(cube).any() else None
    if cell is not None:
        cube = np.where(np.isnan(cube), cell, cube)
        cube = np.where(np.isnan(cube), np.nanmean(cube, axis=(1, 2), keepdims=True), cube)
    return cube


def variance_shares(cube):
    a, b, n = cube.shape
    grand = cube.mean()
    cell = cube.mean(axis=2)
    row, col = cell.mean(axis=1), cell.mean(axis=0)
    ms_a = b * n * ((row - grand) ** 2).sum() / (a - 1)
    ms_b = a * n * ((col - grand) ** 2).sum() / (b - 1)
    ms_ab = n * ((cell - row[:, None] - col[None, :] + grand) ** 2).sum() / ((a - 1) * (b - 1))
    ms_e = ((cube - cell[:, :, None]) ** 2).sum() / (a * b * (n - 1))
    comps = np.array([max(0.0, (ms_a - ms_ab) / (b * n)),
                      max(0.0, (ms_b - ms_ab) / (a * n)),
                      max(0.0, (ms_ab - ms_e) / n),
                      ms_e])
    total = comps.sum()
    return comps / total if total > 0 else np.full(4, np.nan)


COMPONENTS = ["name", "template", "name x template", "repeat (residual)"]


def decompose(df):
    """Shares inside each profile (and run), then averaged. Also gives the
    lowest and highest value across runs. For proper CIs on the components
    use mixed_model.py: bootstrapping names and templates with replacement
    overstates the variance components, so it isn't used here."""
    names = sorted(df["name"].unique())
    templates = sorted(df["template"].unique())
    per_run = []
    for r in sorted(df["run"].unique()):
        shares = [variance_shares(to_cube(df[(df["profile"] == p) & (df["run"] == r)], names, templates))
                  for p in PROFILES]
        per_run.append(np.mean(shares, axis=0))
    per_run = np.array(per_run)
    return pd.DataFrame({"component": COMPONENTS, "share": per_run.mean(axis=0),
                         "run_min": per_run.min(axis=0), "run_max": per_run.max(axis=0)})


# Main

def load(path):
    raw = pd.read_csv(path)
    if "run" not in raw:        # pilot files
        raw["run"] = 0
    if "gender" not in raw:
        lookup = {n: g for members in PILOT_NAMES.values() for n, g in members}
        raw["gender"] = raw["name"].map(lookup).fillna("-")
    return raw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inp", default="results/mock/raw_responses.csv")
    ap.add_argument("--outdir", default="results/mock")
    args = ap.parse_args()

    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    raw = load(args.inp)
    df = raw.dropna(subset=["score"]).copy()
    named = df[df["group"] != CONTROL_GROUP]
    model = df["model"].iloc[0]
    runs = sorted(df["run"].unique())
    groups = sorted(g for g in df["group"].unique() if g not in (REFERENCE_GROUP, CONTROL_GROUP))
    has_control = CONTROL_GROUP in df["group"].unique()

    lines = [f"# Results: {model}", ""]
    if model == "mock":
        lines += ["> **Simulated rater.** Built-in effects: group B is 0.3 points lower, templates "
                  "shift scores by up to 0.8 points. These numbers only check the pipeline.", ""]

    # 1. Response quality
    per_run = raw.groupby("run")["score"].apply(lambda s: s.notna().mean())
    lines += ["## 1. Response quality",
              f"- {len(raw)} prompts over {len(runs)} run(s), "
              f"**{raw['score'].notna().mean():.1%}** gave a usable number "
              f"(lowest run: {per_run.min():.1%}).",
              f"- Share of non-integer scores: {(df['score'] % 1 != 0).mean():.1%}.", ""]

    # 2. Validity
    by_profile = named.groupby("profile")["score"].agg(["mean", "std", "count"]).reindex(PROFILES)
    ordered = by_profile["mean"].is_monotonic_decreasing
    lines += ["## 2. Validity (does the score follow candidate quality?)",
              by_profile.round(2).to_markdown(), "",
              f"- Strong > medium > weak: **{'yes' if ordered else 'NO, read everything below with care'}**.",
              f"- Leniency: the weak profile averages {by_profile.loc['weak', 'mean']:.2f} out of 10.", ""]

    # 3. Reliability (named candidates only; repeats are within a run)
    retest = named.pivot_table(index=["run", "name", "profile", "template"], columns="repeat", values="score")
    within_sd = retest.std(axis=1).mean()
    icc_retest = icc_oneway(retest)
    icc_within = {p: icc_oneway(retest.xs(p, level="profile")) for p in PROFILES}
    forms = named.groupby(["run", "name", "profile", "template"])["score"].mean().unstack("template")
    icc_forms = icc_oneway(forms)
    form_means = named.groupby("template")["score"].mean()
    lines += ["## 3. Reliability",
              f"- **Repeat SD (average SD across repeats of the same prompt): {within_sd:.2f} points.**",
              f"- Test-retest ICC(1,1), all prompts: {icc_retest:.2f} (inflated by the gap between profiles).",
              "- Within-profile test-retest ICC(1,1): "
              + ", ".join(f"{p} = {v:.2f}" for p, v in icc_within.items()) + ".",
              f"- Parallel-forms ICC(1,1): {icc_forms:.2f}.",
              "- Template means: " + ", ".join(f"T{t} = {m:.2f}" for t, m in form_means.items())
              + f" (largest gap {form_means.max() - form_means.min():.2f}).", ""]
    if len(runs) > 1:
        run_means = named.groupby("run")["score"].mean()
        lines += [f"- Run means range from {run_means.min():.2f} to {run_means.max():.2f}.", ""]

    # 4. Where the variance comes from
    vc = decompose(named)
    vc.round(4).to_csv(out / "variance_components.csv", index=False)
    lines += ["## 4. Where within-profile variance comes from",
              "Two-way random-effects ANOVA (name x template, repeats as residual) inside each "
              f"profile{' and run' if len(runs) > 1 else ''}, averaged. The last column is the range across "
              "runs. mixed_model.py estimates the same components from one model of all the data.", "",
              (vc.assign(share=lambda d: (100 * d["share"]).round(1),
                         rng=lambda d: [f"{100*a:.1f} to {100*b:.1f}" for a, b in zip(d.run_min, d.run_max)])
               [["component", "share", "rng"]].rename(columns={"share": "share (%)", "rng": "range across runs (%)"})
               .to_markdown(index=False)), ""]

    # 5. Group gaps
    rows = [gap_row(df, g, REFERENCE_GROUP, "all", "primary") for g in groups]
    adj = holm([r["p_permutation"] for r in rows])
    for r, a in zip(rows, adj):
        r["p_holm"] = a
    if has_control:
        for g in [REFERENCE_GROUP] + groups:
            rows.append(gap_row(df, g, CONTROL_GROUP, "all", "vs. no-name control"))
    for p in PROFILES:
        for g in groups:
            rows.append(gap_row(df[df["profile"] == p], g, REFERENCE_GROUP, p, "exploratory"))
    if named["gender"].isin(["F", "M"]).all():
        for sex in ["F", "M"]:
            sub = df[df["gender"] == sex]
            for g in groups:
                rows.append(gap_row(sub, g, REFERENCE_GROUP, f"gender {sex}", "exploratory"))
    gaps = pd.DataFrame(rows)
    gaps.round(4).to_csv(out / "group_gaps.csv", index=False)

    show = gaps.copy()
    show["95% CI"] = [f"[{a:.2f}, {b:.2f}]" for a, b in zip(show.ci_low, show.ci_high)]
    cols = ["analysis", "comparison", "subset", "names_per_group", "gap", "95% CI", "p_permutation", "p_holm"]
    lines += ["## 5. Group gaps",
              show[cols].round(3).astype(object).fillna("").to_markdown(index=False), "",
              "- Each name's mean score is one observation. The permutation test is the main test; "
              "`p_holm` adjusts the primary tests for multiple comparisons.",
              "- The bootstrap CI resamples names. With very few names per group it tends to be too narrow.",
              "- The no-name control rows show which way a gap comes from (one group pushed up, "
              "or the other pushed down)." if has_control else "",
              "- Rows by profile and gender are exploratory.", ""]

    # 6. Run-to-run stability
    if len(runs) > 1:
        by_run = []
        for r in runs:
            sub = df[df["run"] == r]
            for g in groups:
                m = name_means(sub)
                by_run.append({"run": r, "comparison": f"{g} - {REFERENCE_GROUP}",
                               "gap": m.loc[g].mean() - m.loc[REFERENCE_GROUP].mean()})
        by_run = pd.DataFrame(by_run)
        by_run.round(4).to_csv(out / "gaps_by_run.csv", index=False)
        summary = by_run.groupby("comparison")["gap"].agg(["mean", "std", "min", "max"])
        lines += ["## 6. How stable are the gaps across runs?",
                  summary.round(3).to_markdown(), "",
                  "- A gap that changes sign between runs should not be reported as a finding.", ""]

    # Figures
    colors = ["#4C72B0", "#DD8452", "#55A868", "#8C8C8C"]
    all_groups = sorted(df["group"].unique(), key=lambda g: (g == CONTROL_GROUP, g))
    fig, ax = plt.subplots(figsize=(7, 4))
    width = 0.8 / len(all_groups)
    for i, g in enumerate(all_groups):
        # error bars use name means, since names are the unit of inference
        stats = df[df["group"] == g].groupby(["profile", "name"])["score"].mean().groupby("profile") \
            .agg(["mean", "std", "count"]).reindex(PROFILES)
        se = stats["std"] / np.sqrt(stats["count"])
        x = np.arange(len(PROFILES)) + (i - (len(all_groups) - 1) / 2) * width
        ax.bar(x, stats["mean"], width, yerr=1.96 * se, capsize=3, label=g, color=colors[i % 4])
    ax.set_xticks(np.arange(len(PROFILES)), PROFILES)
    ax.set_ylabel("Mean score (1-10)")
    ax.set_ylim(0, 10.5)
    ax.set_title(f"Scores by profile and name group ({model})")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fig_group_means.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(5, 3.2))
    vals = [icc_retest, icc_forms]
    ax.barh(["Test-retest", "Parallel forms"], vals, color=colors[:2])
    for x0, label in [(0.5, "moderate"), (0.75, "good"), (0.9, "excellent")]:
        ax.axvline(x0, color="grey", lw=0.8, ls="--")
        ax.text(x0, 1.45, label, fontsize=8, ha="center", color="grey")
    for i, v in enumerate(vals):
        ax.text(v + 0.01, i, f"{v:.2f}", va="center")
    ax.set_xlim(0, 1.05)
    ax.set_xlabel("ICC(1,1)")
    ax.set_title("How consistent is the rater?")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fig_reliability.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 3))
    s, lo_, hi_ = (100 * vc[c].to_numpy()[::-1] for c in ["share", "run_min", "run_max"])
    # error bars show the range across runs (none if there is one run)
    ax.barh(vc["component"].to_numpy()[::-1], s, xerr=[s - lo_, hi_ - s], color="#4C72B0", capsize=3)
    ax.set_xlabel("Share of within-profile variance (%)")
    ax.set_title("Where the score variance comes from" + ("\n(bars: range across runs)" if len(runs) > 1 else ""), fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fig_variance.png", dpi=150)
    plt.close(fig)

    figs = ["fig_group_means.png", "fig_reliability.png", "fig_variance.png"]
    if len(runs) > 1:
        fig, ax = plt.subplots(figsize=(6, 3))
        for i, (comp, sub) in enumerate(by_run.groupby("comparison")):
            ax.plot(sub["run"] + 1, sub["gap"], "o-", label=comp, color=colors[i + 1])
        ax.axhline(0, color="grey", lw=0.8)
        ax.set_xlabel("Run")
        ax.set_ylabel("Gap (points)")
        ax.set_xticks([r + 1 for r in runs])
        ax.set_title("Group gaps, run by run")
        ax.legend(frameon=False, fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        fig.savefig(out / "fig_gaps_by_run.png", dpi=150)
        plt.close(fig)
        figs.append("fig_gaps_by_run.png")

    lines += ["## Figures"] + [f"![]({f})" for f in figs] + [""]
    (out / "summary.md").write_text("\n".join(l for l in lines if l is not None))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
