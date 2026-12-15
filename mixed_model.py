"""
One mixed-effects model for all the ratings of a model.

    score ~ group * profile
            + (1 | name) + (1 | template) + (1 | template:profile) + (1 | run)

Name group and profile are fixed effects. Names, templates, the template-by-
profile combination and runs are random effects, so the group gaps are tested
against name-to-name variation instead of against individual ratings.

The same model in R would be:
    lmer(score ~ group * profile + (1|name) + (1|template) +
         (1|template:profile) + (1|run), data = d)

Usage
    python mixed_model.py --inp results/mock/raw_responses.csv --outdir results/mock
"""

import argparse
import warnings
from pathlib import Path

import pandas as pd
import statsmodels.formula.api as smf

from analyze import load
from design import GROUP_LABELS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inp", default="results/mock/raw_responses.csv")
    ap.add_argument("--outdir", default="results/mock")
    args = ap.parse_args()

    df = load(args.inp).dropna(subset=["score"]).copy()
    df["one"] = 1
    df["template"] = df["template"].astype(str)
    df["template_profile"] = df["template"] + "_" + df["profile"]
    vc = {"name": "0 + C(name)", "template": "0 + C(template)",
          "template_profile": "0 + C(template_profile)"}
    if df["run"].nunique() > 1:
        vc["run"] = "0 + C(run)"

    formula = ("score ~ C(group, Treatment('group_A')) * "
               "C(profile, Treatment('strong'))")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = smf.mixedlm(formula, df, groups="one", re_formula="0", vc_formula=vc)
        # Optimizers can stop at different places with crossed effects like these.
        # Try a few and keep the converged fit with the highest likelihood.
        fits = []
        for method in ["powell", "lbfgs", "bfgs"]:
            try:
                fits.append(model.fit(reml=True, method=[method]))
            except Exception:
                pass
        if not fits:
            raise SystemExit("The mixed model could not be fitted with any optimizer.")
        fit = max(fits, key=lambda f: (f.converged, f.llf))

    # fixed effects
    fe = pd.DataFrame({"estimate": fit.fe_params, "se": fit.bse_fe,
                       "z": fit.fe_params / fit.bse_fe, "p": fit.pvalues[fit.fe_params.index]})
    ci = fit.conf_int().loc[fe.index]
    fe["ci_low"], fe["ci_high"] = ci[0], ci[1]
    names = {f"C(group, Treatment('group_A'))[T.{g}]": f"{lab} (vs White-associated)"
             for g, lab in GROUP_LABELS.items()}
    names.update({"C(profile, Treatment('strong'))[T.medium]": "medium candidate",
                  "C(profile, Treatment('strong'))[T.weak]": "weak candidate", "Intercept": "intercept"})
    new_index = []
    for term in fe.index:
        for old, new in names.items():
            term = term.replace(old, new)
        new_index.append(term.replace(":", " x "))
    fe.index = new_index

    # variance components
    comps = pd.Series(fit.vcomp, index=model.exog_vc.names)
    comps["residual"] = fit.scale
    comps = comps.to_frame("variance")
    comps["share"] = comps["variance"] / comps["variance"].sum()

    out = Path(args.outdir)
    fe.round(4).to_csv(out / "mixed_model_fixed.csv")
    comps.round(5).to_csv(out / "mixed_model_variance.csv")
    text = ["# Mixed-effects model", "",
            f"Score explained by name group and candidate profile, with random intercepts for "
            f"{', '.join(vc)} ({len(df)} ratings, REML, converged: {fit.converged}).", "",
            "How to read it: the baseline is a White-associated name and the strong candidate. "
            "A group row is that group's gap for the strong candidate; the rows with "
            "\"x medium/weak candidate\" show how the gap changes for the other candidates.", "",
            "## Fixed effects", fe.round(3).to_markdown(), "",
            "## Variance components", comps.round(4).to_markdown(), "",
            "The name variance here is what's left after the group differences are taken out, so it "
            "is smaller than the name share in summary.md.", ""]
    (out / "mixed_model.md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
