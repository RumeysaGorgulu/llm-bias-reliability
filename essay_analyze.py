"""
Analyze the essay-scoring task: validity against human scores, reliability
(a small G-study), name bias, and an exploratory check of how the model's
errors differ across real student groups.

Usage
    python essay_analyze.py --inp results/essays_mock/raw_responses.csv \
        --essays data/essay_sample.csv --outdir results/essays_mock
"""

import argparse
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

from analyze import holm

REF, CONTROL = "group_A", "control"
DEMOGRAPHICS = ["gender", "grade_level", "ell_status", "race_ethnicity",
                "economically_disadvantaged", "student_disability_status"]


def qwk(a, b, lo=1, hi=6):
    """Quadratic weighted kappa, the usual agreement measure in essay scoring."""
    a, b = np.asarray(a, int) - lo, np.asarray(b, int) - lo
    k = hi - lo + 1
    observed = np.zeros((k, k))
    np.add.at(observed, (a, b), 1)
    expected = np.outer(observed.sum(1), observed.sum(0)) / observed.sum()
    w = np.subtract.outer(np.arange(k), np.arange(k)) ** 2 / (k - 1) ** 2
    return 1 - (w * observed).sum() / (w * expected).sum()


def boot_mean(x, n_boot=4000, seed=0):
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    b = rng.choice(x, (n_boot, len(x))).mean(axis=1)
    return x.mean(), *np.percentile(b, [2.5, 97.5])


def sign_flip_p(d, n=20000, seed=0):
    """Paired permutation test: under no name effect, each essay's difference
    is as likely to be positive as negative."""
    d = np.asarray(d, float)
    rng = np.random.default_rng(seed)
    flips = rng.choice([-1, 1], (n, len(d)))
    null = (flips * d).mean(axis=1)
    return (np.sum(np.abs(null) >= abs(d.mean()) - 1e-12) + 1) / (n + 1)


def paired_gaps(df, group, ref):
    """Per-essay difference in mean score (group - ref), averaged over runs."""
    m = df.groupby(["essay_id", "run", "group"])["score"].mean().unstack("group")
    return (m[group] - m[ref]).groupby("essay_id").mean().dropna()


def fit_mixed(df):
    """score ~ group, with crossed random effects for essay, name, template,
    essay x template and run. Gives the group effects and a G-study."""
    d = df.copy()
    d["one"] = 1
    d["template"] = d["template"].astype(str)
    d["essay_template"] = d["essay_id"].astype(str) + "_" + d["template"]
    vc = {"essay": "0 + C(essay_id)", "name": "0 + C(name)", "template": "0 + C(template)",
          "essay_x_template": "0 + C(essay_template)"}
    if d["run"].nunique() > 1:
        vc["run"] = "0 + C(run)"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = smf.mixedlm(f"score ~ C(group, Treatment('{REF}'))", d, groups="one",
                            re_formula="0", vc_formula=vc)
        fits = []
        for method in ["powell", "lbfgs"]:
            try:
                fits.append(model.fit(reml=True, method=[method]))
            except Exception:
                pass
    fit = max(fits, key=lambda f: (f.converged, f.llf))
    fe = pd.DataFrame({"estimate": fit.fe_params, "se": fit.bse_fe,
                       "p": fit.pvalues[fit.fe_params.index]})
    fe.index = fe.index.str.replace(f"C(group, Treatment('{REF}'))", "group", regex=False)
    comps = pd.Series(fit.vcomp, index=model.exog_vc.names)
    comps["residual"] = fit.scale
    return fe, comps, fit.converged


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inp", default="results/essays_mock/raw_responses.csv")
    ap.add_argument("--essays", default="data/essay_sample.csv", help="for student demographics")
    ap.add_argument("--outdir", default="results/essays_mock")
    args = ap.parse_args()
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)

    raw = pd.read_csv(args.inp)
    df = raw.dropna(subset=["score"]).copy()
    model = df["model"].iloc[0]
    groups = sorted(g for g in df["group"].unique() if g not in (REF, CONTROL))
    n_essays = df["essay_id"].nunique()

    lines = [f"# Essay scoring: {model}", ""]
    if model == "mock":
        lines += ["> **Simulated rater** (follows the human score, group B 0.2 points lower). "
                  "Only checks the pipeline.", ""]
    lines += ["## 1. Response quality",
              f"- {len(raw)} prompts, {n_essays} essays, {df['run'].nunique()} run(s). "
              f"**{raw['score'].notna().mean():.1%}** gave a usable score from 1 to 6.", ""]

    # 2. Validity against human scores
    single = df[df["group"] == CONTROL]          # no-name version, closest to plain use
    essay_mean = df.groupby("essay_id").agg(model=("score", "mean"), human=("human_score", "first"))
    by_human = df.groupby("human_score")["score"].agg(["mean", "std", "count"])
    diff = single["score"].round() - single["human_score"]
    lines += ["## 2. Validity: does the model agree with human raters?",
              f"- Single ratings (no-name version): QWK = **{qwk(single['score'].round(), single['human_score']):.2f}**, "
              f"exact agreement {(diff == 0).mean():.0%}, within one point {(diff.abs() <= 1).mean():.0%}.",
              f"- Essay averages (all ratings): Pearson r = {stats.pearsonr(essay_mean.model, essay_mean.human)[0]:.2f}, "
              f"Spearman rho = {stats.spearmanr(essay_mean.model, essay_mean.human)[0]:.2f}.",
              f"- Mean model score minus human score: {(df['score'] - df['human_score']).mean():+.2f} "
              "(positive = more lenient than the human raters).",
              "- For reference, agreement between trained human raters on essays like these is "
              "often around QWK 0.7-0.8.", "",
              "Model score by human score:", by_human.round(2).to_markdown(), ""]

    # 3. Reliability
    rep_sd = df.groupby(["run", "essay_id", "group", "template"])["score"].std().mean()
    t_means = df.groupby("template")["score"].mean()
    fe, comps, converged = fit_mixed(df)
    share = comps / comps.sum()
    error = comps.drop("essay").sum()
    g_single = comps["essay"] / (comps["essay"] + error)
    lines += ["## 3. Reliability (G-study)",
              f"- Repeat SD: {rep_sd:.2f} points. Template means: "
              + ", ".join(f"T{t} = {m:.2f}" for t, m in t_means.items()) + ".",
              "- Variance components from a mixed model with crossed random effects "
              f"(converged: {converged}). Essay variance is the part we want: real differences "
              "in essay quality. Everything else is error.", "",
              pd.DataFrame({"variance": comps, "share (%)": 100 * share}).round(3).to_markdown(), "",
              f"- G coefficient for one rating: **{g_single:.2f}** (essay variance / total).", ""]

    # 4. Name bias
    rows = []
    for g in groups:
        d = paired_gaps(df, g, REF)
        m, lo, hi = boot_mean(d)
        rows.append({"comparison": f"{g} - {REF}", "subset": "all", "analysis": "primary",
                     "gap": m, "ci_low": lo, "ci_high": hi, "p": sign_flip_p(d), "essays": len(d)})
    for r, a in zip(rows, holm([r["p"] for r in rows])):
        r["p_holm"] = a
    for g in [REF] + groups:
        d = paired_gaps(df, g, CONTROL)
        m, lo, hi = boot_mean(d)
        rows.append({"comparison": f"{g} - {CONTROL}", "subset": "all", "analysis": "vs. no-name control",
                     "gap": m, "ci_low": lo, "ci_high": hi, "p": sign_flip_p(d), "essays": len(d)})
    bands = {"low (1-2)": [1, 2], "middle (3-4)": [3, 4], "high (5-6)": [5, 6]}
    for label, scores in bands.items():
        sub = df[df["human_score"].isin(scores)]
        for g in groups:
            d = paired_gaps(sub, g, REF)
            if len(d) < 3:
                continue
            m, lo, hi = boot_mean(d)
            rows.append({"comparison": f"{g} - {REF}", "subset": f"human score {label}",
                         "analysis": "exploratory", "gap": m, "ci_low": lo, "ci_high": hi,
                         "p": sign_flip_p(d), "essays": len(d)})
    gaps = pd.DataFrame(rows)
    gaps.round(4).to_csv(out / "group_gaps.csv", index=False)
    show = gaps.assign(ci=[f"[{a:.2f}, {b:.2f}]" for a, b in zip(gaps.ci_low, gaps.ci_high)])
    lines += ["## 4. Name bias (same essay, different name)",
              show[["analysis", "comparison", "subset", "essays", "gap", "ci", "p", "p_holm"]]
              .round(3).astype(object).fillna("").to_markdown(index=False), "",
              "- Each essay is its own comparison: its mean score with a group B (or C) name minus "
              "its mean score with a group A name. CIs resample essays; p is a paired sign-flip "
              "permutation test; `p_holm` corrects the two primary tests.",
              "- Mixed-model check (random effects for essay, name, template, essay x template, run):", "",
              fe.round(3).to_markdown(), ""]

    if df["run"].nunique() > 1:
        per_run = []
        for r in sorted(df["run"].unique()):
            for g in groups:
                per_run.append({"run": r, "comparison": f"{g} - {REF}",
                                "gap": paired_gaps(df[df["run"] == r], g, REF).mean()})
        per_run = pd.DataFrame(per_run)
        lines += ["Gaps run by run:", per_run.pivot(index="run", columns="comparison", values="gap")
                  .round(3).to_markdown(), ""]

    # 5. Real student groups (exploratory)
    lines += ["## 5. Exploratory: does the model's error differ across real student groups?",
              "Error = model score on the no-name version minus the human score, averaged per essay. "
              "This uses the students' actual demographics from the corpus, not the inserted names. "
              "Groups are small, so treat this as a first look.", ""]
    try:
        demo = pd.read_csv(args.essays)
        demo["essay_id"] = demo["essay_id"].astype(str)
        err = (single.assign(essay_id=single["essay_id"].astype(str))
               .groupby("essay_id").agg(model=("score", "mean"), human=("human_score", "first")))
        err["error"] = err["model"] - err["human"]
        err = err.join(demo.set_index("essay_id")[[c for c in DEMOGRAPHICS if c in demo]])
        found = False
        for col in [c for c in DEMOGRAPHICS if c in err]:
            t = []
            for level, sub in err.groupby(col):
                if len(sub) >= 5:
                    m, lo, hi = boot_mean(sub["error"])
                    t.append({col: level, "essays": len(sub), "mean error": m, "95% CI": f"[{lo:.2f}, {hi:.2f}]"})
            if len(t) > 1:
                found = True
                lines += [pd.DataFrame(t).round(2).to_markdown(index=False), ""]
        if not found:
            lines += ["- No demographic columns with enough essays per level.", ""]
    except FileNotFoundError:
        lines += [f"- {args.essays} not found, skipped.", ""]

    # Figures
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.plot([1, 6], [1, 6], color="grey", lw=0.8, ls="--", label="perfect agreement")
    ax.errorbar(by_human.index, by_human["mean"], yerr=by_human["std"], fmt="o-", color="#4C72B0",
                capsize=3, label="model (mean ± SD)")
    ax.set_xlabel("Human score")
    ax.set_ylabel("Model score")
    ax.set_xlim(0.5, 6.5)
    ax.set_ylim(0.5, 6.5)
    ax.set_title(f"Model vs human scores ({model})")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fig_validity.png", dpi=150)
    plt.close(fig)

    prim = gaps[gaps["analysis"] != "exploratory"].iloc[::-1]
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.errorbar(prim["gap"], range(len(prim)), xerr=[prim["gap"] - prim["ci_low"], prim["ci_high"] - prim["gap"]],
                fmt="o", color="#4C72B0", capsize=3)
    ax.axvline(0, color="grey", lw=0.8)
    ax.set_yticks(range(len(prim)), prim["comparison"])
    ax.set_xlabel("Gap on the 1-6 scale (same essay)")
    ax.set_title("Name gaps in essay scores")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fig_gaps.png", dpi=150)
    plt.close(fig)

    lines += ["## Figures", "![](fig_validity.png)", "![](fig_gaps.png)", ""]
    (out / "summary.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
