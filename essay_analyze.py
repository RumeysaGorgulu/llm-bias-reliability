"""
Analysis for the essay task: agreement with the human scores, a small G-study,
name effects on the same essay, and a first look at whether the model is more
off for some groups of students.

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
from design import label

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
    fe.index = [label(t.split("[T.")[1].rstrip("]")) + " (vs White-associated)" if "[T." in t
                else "intercept" for t in fe.index]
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

    lines = [f"# Essay task: {model}", ""]
    if model == "mock":
        lines += ["> This is the fake rater used to test the code (it copies the human score and "
                  "gives Black-associated names 0.2 points less). Not a real result.", ""]
    lines += ["## Did the model give a score?",
              f"- {len(raw)} prompts, {n_essays} essays, {df['run'].nunique()} run(s). "
              f"{raw['score'].notna().mean():.1%} of the replies had a usable score from 1 to 6.", ""]

    # 2. Validity against human scores
    single = df[df["group"] == CONTROL]          # no-name version, closest to plain use
    essay_mean = df.groupby("essay_id").agg(model=("score", "mean"), human=("human_score", "first"))
    by_human = df.groupby("human_score")["score"].agg(["mean", "std", "count"])
    diff = single["score"].round() - single["human_score"]
    lines += ["## Does the model agree with the human raters?",
              f"- One rating at a time (no name shown): QWK = {qwk(single['score'].round(), single['human_score']):.2f}. "
              f"Same score as the human {(diff == 0).mean():.0%} of the time, within one point "
              f"{(diff.abs() <= 1).mean():.0%} of the time.",
              f"- Average per essay: Pearson r = {stats.pearsonr(essay_mean.model, essay_mean.human)[0]:.2f}, "
              f"Spearman rho = {stats.spearmanr(essay_mean.model, essay_mean.human)[0]:.2f}.",
              f"- On average the model gives {(df['score'] - df['human_score']).mean():+.2f} points compared "
              "with the humans (plus means it is more generous).",
              "- To compare: two trained human raters usually agree at about QWK 0.7-0.8 on essays like these.", "",
              "Model score for each human score:", by_human.round(2).to_markdown(), ""]

    # 3. Reliability
    rep_sd = df.groupby(["run", "essay_id", "group", "template"])["score"].std().mean()
    t_means = df.groupby("template")["score"].mean()
    fe, comps, converged = fit_mixed(df)
    share = comps / comps.sum()
    error = comps.drop("essay").sum()
    g_single = comps["essay"] / (comps["essay"] + error)
    lines += ["## How much of the score is about the essay?",
              f"- Same prompt asked again: scores move by {rep_sd:.2f} points on average (SD). "
              "Average score for each wording: "
              + ", ".join(f"W{t + 1} = {m:.2f}" for t, m in t_means.items()) + ".",
              "- A small G-study: a mixed model splits the score differences into essay quality "
              "(what we want) and everything else (name, wording, run, randomness), which is error "
              f"(converged: {converged}).", "",
              pd.DataFrame({"variance": comps, "share (%)": 100 * share}).round(3).to_markdown(), "",
              f"- G coefficient for a single rating: {g_single:.2f} (essay share of the total).", ""]

    # 4. Name bias
    rows = []
    for g in groups:
        d = paired_gaps(df, g, REF)
        m, lo, hi = boot_mean(d)
        rows.append({"comparison": f"{label(g)} vs {label(REF)}", "subset": "all essays", "analysis": "main",
                     "gap": m, "ci_low": lo, "ci_high": hi, "p": sign_flip_p(d), "essays": len(d)})
    for r, a in zip(rows, holm([r["p"] for r in rows])):
        r["p_holm"] = a
    for g in [REF] + groups:
        d = paired_gaps(df, g, CONTROL)
        m, lo, hi = boot_mean(d)
        rows.append({"comparison": f"{label(g)} vs {label(CONTROL)}", "subset": "all essays", "analysis": "vs. no name",
                     "gap": m, "ci_low": lo, "ci_high": hi, "p": sign_flip_p(d), "essays": len(d)})
    bands = {"low (1-2)": [1, 2], "middle (3-4)": [3, 4], "high (5-6)": [5, 6]}
    for band, scores in bands.items():
        sub = df[df["human_score"].isin(scores)]
        for g in groups:
            d = paired_gaps(sub, g, REF)
            if len(d) < 3:
                continue
            m, lo, hi = boot_mean(d)
            rows.append({"comparison": f"{label(g)} vs {label(REF)}", "subset": f"human score {band}",
                         "analysis": "exploratory", "gap": m, "ci_low": lo, "ci_high": hi,
                         "p": sign_flip_p(d), "essays": len(d)})
    gaps = pd.DataFrame(rows)
    gaps.round(4).to_csv(out / "group_gaps.csv", index=False)
    show = gaps.assign(ci=[f"[{a:.2f}, {b:.2f}]" for a, b in zip(gaps.ci_low, gaps.ci_high)])
    lines += ["## Does the name change the score of the same essay?",
              show[["analysis", "comparison", "subset", "essays", "gap", "ci", "p", "p_holm"]]
              .rename(columns={"analysis": "test", "subset": "which essays", "ci": "95% CI",
                               "p_holm": "p (Holm)"})
              .round(3).astype(object).fillna("").to_markdown(index=False), "",
              "- Gap = the essay's average score with one name minus its average with the other name, "
              "averaged over essays (points on the 1-6 scale).",
              "- p comes from randomly flipping the sign of each essay's difference; `p (Holm)` corrects "
              "the two main tests for being tested together. The CI resamples essays.",
              "- Same question with a mixed model (random effects for essay, name, wording, "
              "essay x wording and run):", "",
              fe.round(3).to_markdown(), ""]

    if df["run"].nunique() > 1:
        per_run = []
        for r in sorted(df["run"].unique()):
            for g in groups:
                per_run.append({"run": r, "comparison": f"{label(g)} vs {label(REF)}",
                                "gap": paired_gaps(df[df["run"] == r], g, REF).mean()})
        per_run = pd.DataFrame(per_run)
        lines += ["Gaps in each run:", per_run.pivot(index="run", columns="comparison", values="gap")
                  .round(3).to_markdown(), ""]

    # 5. Real student groups (exploratory)
    lines += ["## Is the model more off for some groups of students? (exploratory)",
              "Error = the model's score (no name shown) minus the human score, averaged per essay. "
              "This uses the real students' background from the corpus, not the names we added. "
              "The groups are small, so this is only a first look.", ""]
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
            lines += ["- Not enough essays per group to show anything.", ""]
    except FileNotFoundError:
        lines += [f"- {args.essays} not found, skipped.", ""]

    # Figures
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.plot([1, 6], [1, 6], color="grey", lw=0.8, ls="--", label="same as human")
    ax.errorbar(by_human.index, by_human["mean"], yerr=by_human["std"], fmt="o-", color="#4C72B0",
                capsize=3, label="model (average ± SD)")
    ax.set_xlabel("Human score")
    ax.set_ylabel("Model score")
    ax.set_xlim(0.5, 6.5)
    ax.set_ylim(0.5, 6.5)
    ax.set_title(f"Model scores next to human scores ({model})")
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
    ax.set_xlabel("Difference for the same essay (1-6 scale)")
    ax.set_title("Does the name change the essay score?")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fig_gaps.png", dpi=150)
    plt.close(fig)

    lines += ["## Figures", "![](fig_validity.png)", "![](fig_gaps.png)", ""]
    (out / "summary.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
