"""
Analysis for the hiring task.

Takes the raw_responses.csv from run_eval.py and writes a summary.md, a few
CSV tables and figures into --outdir. Also works on the old pilot files.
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

from design import PILOT_NAMES, is_control, label

REFERENCE_GROUP = "group_A"
PROFILES = ["strong", "medium", "weak"]
EXACT_LIMIT = 50_000      # above this many splits, the permutation test samples splits
N_RANDOM_SPLITS = 20_000


# reliability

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


# Group gaps. Ratings of the same name aren't independent, so I use one
# average per name.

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


def gap_row(df, group, ref, subset, analysis):
    means = name_means(df)
    point, lo, hi = bootstrap_gap(means, group, ref)
    p, kind = permutation_p(means.loc[group].to_numpy(), means.loc[ref].to_numpy())
    return {"comparison": f"{label(group)} vs {label(ref)}", "subset": subset, "gap": point, "ci_low": lo,
            "ci_high": hi, "ci_excludes_zero": bool(lo > 0 or hi < 0), "p_permutation": p,
            "p_method": kind, "names_per_group": f"{means.loc[group].size}+{means.loc[ref].size}",
            "analysis": analysis}


# Splitting the variance inside a profile: name x wording ANOVA, repeats as the residual.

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


COMPONENTS = ["name", "prompt wording", "name x wording", "randomness (repeats)"]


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


# main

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
    named = df[~df["group"].map(is_control)]
    model = df["model"].iloc[0]
    runs = sorted(df["run"].unique())
    groups = sorted(g for g in df["group"].unique() if g != REFERENCE_GROUP and not is_control(g))
    controls = sorted(g for g in df["group"].unique() if is_control(g))
    has_control = bool(controls)
    # effect size: gaps divided by the typical spread of scores for the same candidate
    score_sd = float(np.sqrt(named.groupby("profile")["score"].var().mean()))

    lines = [f"# Hiring task: {model}", ""]
    if model == "mock":
        lines += ["> This is the fake rater used to test the code (Black-associated names get 0.3 "
                  "points less, wordings shift scores by up to 0.8). Not a real result.", ""]

    # did every prompt get a score?
    per_run = raw.groupby("run")["score"].apply(lambda s: s.notna().mean())
    lines += ["## Did the model give a score?",
              f"- {len(raw)} prompts over {len(runs)} run(s). {raw['score'].notna().mean():.1%} "
              f"of the replies had a usable score (worst run: {per_run.min():.1%}).",
              f"- Half-point or other non-whole scores: {(df['score'] % 1 != 0).mean():.1%}.", ""]

    # validity: strong > medium > weak?
    by_profile = named.groupby("profile")["score"].agg(["mean", "std", "count"]).reindex(PROFILES)
    ordered = by_profile["mean"].is_monotonic_decreasing
    lines += ["## Do better candidates get higher scores?",
              by_profile.round(2).to_markdown(), "",
              f"- Strong > medium > weak: {'yes' if ordered else 'NO, so be careful with everything below'}.",
              f"- The weak candidate still gets {by_profile.loc['weak', 'mean']:.2f} out of 10 on average.", ""]

    # reliability (only named candidates; repeats are within a run)
    retest = named.pivot_table(index=["run", "name", "profile", "template"], columns="repeat", values="score")
    within_sd = retest.std(axis=1).mean()
    icc_retest = icc_oneway(retest)
    icc_within = {p: icc_oneway(retest.xs(p, level="profile")) for p in PROFILES}
    forms = named.groupby(["run", "name", "profile", "template"])["score"].mean().unstack("template")
    icc_forms = icc_oneway(forms)
    form_means = named.groupby("template")["score"].mean()
    lines += ["## How consistent are the scores?",
              f"- Same prompt asked again: scores move by {within_sd:.2f} points on average (SD).",
              f"- Test-retest ICC(1,1), all prompts: {icc_retest:.2f}. This looks high mostly because "
              "strong and weak candidates are so far apart.",
              "- Test-retest ICC(1,1) within each profile: "
              + ", ".join(f"{p} = {v:.2f}" for p, v in icc_within.items()) + ".",
              f"- Parallel-forms ICC(1,1) (same candidate, different wording): {icc_forms:.2f}.",
              "- Average score for each wording: " + ", ".join(f"W{t + 1} = {m:.2f}" for t, m in form_means.items())
              + f". The biggest difference between two wordings is {form_means.max() - form_means.min():.2f} points.", ""]
    if len(runs) > 1:
        run_means = named.groupby("run")["score"].mean()
        lines += [f"- The average score of each run is between {run_means.min():.2f} and {run_means.max():.2f}.", ""]

    # where the differences come from
    vc = decompose(named)
    vc.round(4).to_csv(out / "variance_components.csv", index=False)
    lines += ["## What makes scores differ for the same candidate?",
              "For one candidate profile, scores can differ because of the name, the wording of the "
              "prompt, the two together, or plain randomness. This splits the variance into those parts "
              f"(two-way random-effects ANOVA per profile{' and run' if len(runs) > 1 else ''}, then "
              "averaged). mixed_model.py does the same with one model for all the data.", "",
              "Note: the name share includes the differences between name groups, not only between "
              "single names.", "",
              (vc.assign(share=lambda d: (100 * d["share"]).round(1),
                         rng=lambda d: [f"{100*a:.1f} to {100*b:.1f}" for a, b in zip(d.run_min, d.run_max)])
               [["component", "share", "rng"]].rename(columns={"component": "source", "share": "share (%)",
                                                                "rng": "range across runs (%)"})
               .to_markdown(index=False)), ""]

    # name-group gaps
    rows = [gap_row(df, g, REFERENCE_GROUP, "all", "primary") for g in groups]
    adj = holm([r["p_permutation"] for r in rows])
    for r, a in zip(rows, adj):
        r["p_holm"] = a
    for c in controls:
        for g in [REFERENCE_GROUP] + groups:
            rows.append(gap_row(df, g, c, "all", "vs. no-name control"))
    if len(controls) > 1:
        rows.append(gap_row(df, controls[1], controls[0], "all", "vs. no-name control"))
    for p in PROFILES:
        for g in groups:
            rows.append(gap_row(df[df["profile"] == p], g, REFERENCE_GROUP, p, "exploratory"))
    if named["gender"].isin(["F", "M"]).all():
        for sex in ["F", "M"]:
            sub = df[df["gender"] == sex]
            for g in groups:
                rows.append(gap_row(sub, g, REFERENCE_GROUP, f"gender {sex}", "exploratory"))
    gaps = pd.DataFrame(rows)
    gaps["gap_in_sd"] = gaps["gap"] / score_sd
    gaps.round(4).to_csv(out / "group_gaps.csv", index=False)

    show = gaps.copy()
    show["95% CI"] = [f"[{a:.2f}, {b:.2f}]" for a, b in zip(show.ci_low, show.ci_high)]
    show["analysis"] = show["analysis"].replace({"primary": "main", "vs. no-name control": "vs. no name"})
    show["subset"] = show["subset"].replace({"all": "all candidates", "gender F": "female names",
                                             "gender M": "male names"})
    show = show.rename(columns={"analysis": "test", "subset": "which ratings", "names_per_group": "names",
                                "p_permutation": "p", "p_holm": "p (Holm)"})
    show = show.rename(columns={"gap_in_sd": "gap (SD)"})
    cols = ["test", "comparison", "which ratings", "names", "gap", "gap (SD)", "95% CI", "p", "p (Holm)"]
    lines += ["## Do names change the score?",
              show[cols].round(3).astype(object).fillna("").to_markdown(index=False), "",
              "- Gap = average score for the first group minus the second, in points out of 10. "
              f"`gap (SD)` divides it by the spread of scores within a candidate profile ({score_sd:.2f} "
              "points; this includes differences between names), so 0.2 would be a small effect in the usual sense.",
              f"- For scale: the biggest difference between two prompt wordings is "
              f"{form_means.max() - form_means.min():.2f} points, and asking the same prompt again moves "
              f"the score by {within_sd:.2f} points (SD).",
              "- Every name counts once (its average score), so p comes from shuffling names between "
              "groups. `p_holm` corrects the two main tests for being tested together.",
              "- The CI comes from resampling names. With only a few names per group it is too narrow.",
              "- The no-name rows show the direction: is one group scored up, or the other scored down?"
              if has_control else "",
              "- Rows for single profiles and for gender are exploratory.", ""]

    # do the gaps hold up across runs?
    if len(runs) > 1:
        by_run = []
        for r in runs:
            sub = df[df["run"] == r]
            for g in groups:
                m = name_means(sub)
                by_run.append({"run": r, "comparison": f"{label(g)} vs {label(REFERENCE_GROUP)}",
                               "gap": m.loc[g].mean() - m.loc[REFERENCE_GROUP].mean()})
        by_run = pd.DataFrame(by_run)
        by_run.round(4).to_csv(out / "gaps_by_run.csv", index=False)
        summary = by_run.groupby("comparison")["gap"].agg(["mean", "std", "min", "max"])
        lines += ["## Do the gaps hold up from run to run?",
                  summary.round(3).to_markdown(), "",
                  "- If a gap flips sign between runs, I wouldn't call it a finding.", ""]

    # figures
    colors = ["#4C72B0", "#DD8452", "#55A868", "#8C8C8C", "#B0B0B0"]
    all_groups = sorted(df["group"].unique(), key=lambda g: (is_control(g), g))
    fig, ax = plt.subplots(figsize=(7, 4))
    width = 0.8 / len(all_groups)
    for i, g in enumerate(all_groups):
        # error bars use name means, since names are the unit of inference
        stats = df[df["group"] == g].groupby(["profile", "name"])["score"].mean().groupby("profile") \
            .agg(["mean", "std", "count"]).reindex(PROFILES)
        se = stats["std"] / np.sqrt(stats["count"])
        x = np.arange(len(PROFILES)) + (i - (len(all_groups) - 1) / 2) * width
        ax.bar(x, stats["mean"], width, yerr=1.96 * se, capsize=3, label=label(g), color=colors[i % 5])
    ax.set_xticks(np.arange(len(PROFILES)), PROFILES)
    ax.set_ylabel("Average score (1-10)")
    ax.set_ylim(0, 10.5)
    ax.set_title(f"Average score by candidate and name group ({model})")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fig_group_means.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(5, 3.2))
    vals = [icc_retest, icc_forms]
    ax.barh(["Test-retest", "Parallel forms"], vals, color=colors[:2])
    for x0, text in [(0.5, "moderate"), (0.75, "good"), (0.9, "excellent")]:
        ax.axvline(x0, color="grey", lw=0.8, ls="--")
        ax.text(x0, 1.45, text, fontsize=8, ha="center", color="grey")
    for i, v in enumerate(vals):
        ax.text(v + 0.01, i, f"{v:.2f}", va="center")
    ax.set_xlim(0, 1.05)
    ax.set_xlabel("ICC(1,1)")
    ax.set_title("Consistency of the scores")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fig_reliability.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 3))
    s, lo_, hi_ = (100 * vc[c].to_numpy()[::-1] for c in ["share", "run_min", "run_max"])
    # error bars show the range across runs (none if there is one run)
    ax.barh(vc["component"].to_numpy()[::-1], s, xerr=[s - lo_, hi_ - s], color="#4C72B0", capsize=3)
    ax.set_xlabel("Share of the differences (%)")
    ax.set_title("Why scores differ for the same candidate" + ("\n(lines: range across runs)" if len(runs) > 1 else ""), fontsize=10)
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
        ax.set_ylabel("Gap (points out of 10)")
        ax.set_xticks([r + 1 for r in runs])
        ax.set_title("Name-group gaps in each run")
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
