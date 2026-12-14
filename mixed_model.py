"""
Mixed-effects model for the ratings, with crossed random effects.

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
        fit = max(fits, key=lambda f: (f.converged, f.llf))

    # fixed effects
    fe = pd.DataFrame({"estimate": fit.fe_params, "se": fit.bse_fe,
                       "z": fit.fe_params / fit.bse_fe, "p": fit.pvalues[fit.fe_params.index]})
    ci = fit.conf_int().loc[fe.index]
    fe["ci_low"], fe["ci_high"] = ci[0], ci[1]
    fe.index = (fe.index.str.replace("C(group, Treatment('group_A'))", "group", regex=False)
                .str.replace("C(profile, Treatment('strong'))", "profile", regex=False))

    # variance components
    comps = pd.Series(fit.vcomp, index=model.exog_vc.names)
    comps["residual"] = fit.scale
    comps = comps.to_frame("variance")
    comps["share"] = comps["variance"] / comps["variance"].sum()

    out = Path(args.outdir)
    fe.round(4).to_csv(out / "mixed_model_fixed.csv")
    comps.round(5).to_csv(out / "mixed_model_variance.csv")
    text = ["# Mixed-effects model", "",
            f"`{formula}` with random intercepts for {', '.join(vc)}. REML fit, "
            f"{len(df)} ratings, converged: {fit.converged}.", "",
            "Reference levels: group_A, strong profile. So `group[T.group_B]` is the B minus A gap "
            "for the strong profile, and the interaction terms say how that gap changes for medium "
            "and weak profiles.", "",
            "## Fixed effects", fe.round(3).to_markdown(), "",
            "## Variance components", comps.round(4).to_markdown(), "",
            "Note: the name variance here is what is left after the group effect, so it is smaller "
            "than the name share in analyze.py's ANOVA, which includes group differences.", ""]
    (out / "mixed_model.md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
