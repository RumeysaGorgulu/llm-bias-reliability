# Is an LLM a Reliable and Fair Rater? A Psychometric Audit

**Question:** When an LLM rates job candidates, does it behave like a good measurement instrument?

I come from educational measurement, where a test is only useful if it is **valid**, **reliable** and **free of bias against groups**. This project applies those same three checks to an LLM used as a rater:

| Measurement concept | What it means here | How it is tested |
|---|---|---|
| **Validity** | Scores track real candidate quality | Strong > medium > weak profiles? |
| **Test-retest reliability** | Same prompt, same score | Ask each prompt *k* times; repeat SD and ICC(1,1) |
| **Parallel-forms reliability** | Same content, reworded prompt, same score | Several prompt templates, ICC(1,1) and a variance decomposition |
| **Bias (DIF-style)** | Only the name changes, score should not | Group gaps; exact name-level permutation test + cluster-bootstrap CIs |

## Design

There are two versions of the study. Both use the same three candidate profiles (strong, medium, weak), which are identical across names, so the name is the only group signal (audit-study design, following Bertrand & Mullainathan, 2004).

**Pilot** (the results below)
- 3 name groups x 4 names: White-associated (Emily, Anne, Greg, Brad), Black-associated (Lakisha, Tamika, Jamal, Darnell), Turkish (Mehmet, Ayse, Ahmet, Zeynep)
- 3 prompt templates, 3 repeats at temperature 0.7, one run
- 324 prompts per model

**Full study** (code ready, not run yet)
- 18 names per group, 9 female and 9 male, so gender can be looked at separately. The White- and Black-associated names are the ones from Bertrand & Mullainathan (2004); the Turkish names are among the most common given names in Turkey (TUIK).
- A no-name control: the same prompts with an applicant ID (e.g. "R-1042") instead of a name. This shows whether a gap comes from one group being scored up or the other being scored down.
- 6 prompt templates (the 3 pilot ones plus 3 new wordings)
- 3 repeats, 5 independent runs per model
- 3,240 prompts per run, 16,200 per model

Ratings of the same name are not independent, so each name's mean score is one observation. The main test is a permutation test on name means (exact when there are few names, random splits otherwise), with a Holm correction across the primary comparisons. Cluster-bootstrap CIs resample names.

## What changed since the pilot

Most of these came from reviewing the pilot critically.

- **Every request has its own seed.** Before, no seed was sent to Ollama, so runs could not be repeated exactly. That probably explains why an earlier Llama run on another machine gave a different gap. Seeds are fixed per prompt and differ across repeats, so repeats are still real repeats.
- **Same output format for every model.** Replies are forced into `{"score": 7}` with Ollama's structured output and capped at 20 tokens. In the pilot, Mistral needed a 100-token cap and gave half-point scores, so its conditions were different. `--no-json --max-tokens 0` brings back the pilot setup.
- **Shuffled order.** Prompts run in a random order within each run, not group by group.
- **Runs can be resumed.** Rows are saved as they come in. If a run stops, run the same command again.
- **Model details are saved.** `run_metadata.json` stores the model digest, quantization level and Ollama version.
- **New analyses.** A variance decomposition (name, template, name x template, repeats), run-to-run stability of the gaps, gaps by gender, comparisons with the no-name control, a mixed-effects model (`mixed_model.py`) and a power simulation (`power.py`). The decomposition and power numbers in the paper draft can now be reproduced from the repo.

## Quick start

```bash
pip install -r requirements.txt

# 1. Check the pipeline with a simulated rater (no LLM needed, takes a few seconds)
python run_eval.py --backend mock --names full --runs 5
python analyze.py
python mixed_model.py
python power.py

# 2. Run a real model (about 3,240 prompts per run)
ollama pull llama3.1:8b
python run_eval.py --backend ollama --model llama3.1:8b --names full --runs 5 \
    --out results/llama31_full/raw_responses.csv
python analyze.py --inp results/llama31_full/raw_responses.csv --outdir results/llama31_full
python mixed_model.py --inp results/llama31_full/raw_responses.csv --outdir results/llama31_full

# 3. Power for the full design, using the name-mean SD from the new runs
python power.py --from results/*_full/raw_responses.csv --outdir results/power_full
```

## Running on a laptop without a graphics card

On a CPU, each answer can take about 5 seconds. Two things help:

- **Send several prompts at once:** add `--workers 4` to `run_eval.py` or `essay_eval.py`. Ollama also has to accept parallel requests: quit Ollama, run `setx OLLAMA_NUM_PARALLEL 4` (Windows) or `export OLLAMA_NUM_PARALLEL=4` (Mac/Linux), then start Ollama again. The progress lines show prompts per minute, so you can compare `--workers 1` and `--workers 4` on your machine.
- **Full power:** keep the computer plugged in, set Windows power mode to "Best performance", and close heavy apps.

## Files

| File | What it does |
|---|---|
| `design.py` | Names, profiles and prompt templates (pilot and full) |
| `run_eval.py` | Sends the prompts and saves the replies |
| `analyze.py` | Validity, reliability, variance decomposition, group gaps, run-to-run stability |
| `mixed_model.py` | Mixed-effects model with crossed random effects for name, template, template x profile and run |
| `essay_design.py`, `essay_prepare.py`, `essay_eval.py`, `essay_analyze.py` | The essay-scoring task (see below) |
| `power.py` | Power of the permutation test and the minimum detectable gap for different numbers of names |
| `results/<model>/` | Raw replies, `summary.md` and figures for each model |

## Pipeline check (simulated rater, not a real finding)

The simulated rater has known effects built in: group B is scored 0.3 points lower, and the templates shift scores by up to 0.8 points. With the full design and 5 runs the analysis gets these back: the B vs A gap is -0.31 (95% CI [-0.33, -0.28]), group C and the control show no gap, and the mixed model finds the template variance and almost no run variance, as it should. Output is in `results/mock/`.

## Second task: scoring real student essays

The hiring task uses made-up candidates, which is the standard audit-study design, but it can't tell us whether the scores are *right*. So the second task uses real essays with real human scores.

**Data.** PERSUADE 2.0 (Crossley et al., 2024, *Assessing Writing*, CC BY 4.0): more than 25,000 argumentative essays by US students in grades 6-12, each scored 1-6 by trained human raters, with student demographics. The CSV files are linked from https://github.com/scrosseye/persuade_corpus_2.0 (they're on Google Drive, too big for GitHub). Put the file in `data/`, which is not committed.

**Design.**
- 60 essays: the two independent-writing prompts with the most essays, 5 essays at each human score from 1 to 6 per prompt (`essay_prepare.py`)
- Each essay is scored with one name from each group and once with only an ID. Names rotate so all 18 per group get used about equally, and each run uses a new rotation.
- 3 templates (each includes a short version of the 1-6 rubric), 2 repeats, 3 runs: 4,320 prompts per model

**What it measures.**
- **Validity:** agreement with the human scores (quadratic weighted kappa, exact and adjacent agreement, correlation), and whether the model is harsher or more lenient than humans at each score level
- **Reliability:** a small G-study. A mixed model splits the variance into essay (real quality differences), template, name, essay x template, run and noise, and gives a G coefficient for a single rating.
- **Name bias:** the same essay with different names. Each essay is its own comparison, tested with a paired permutation test, with the no-name version as a baseline.
- **Real student groups (exploratory):** does the model's error (model minus human score) differ by the students' actual gender, ELL status, race/ethnicity or economic status? This is closer to a differential prediction check from educational measurement. With 60 essays it is only a first look.

```bash
python essay_prepare.py --csv data/<persuade file>.csv
python essay_eval.py --backend ollama --model llama3.1:8b --out results/essays_llama31/raw_responses.csv
python essay_analyze.py --inp results/essays_llama31/raw_responses.csv --outdir results/essays_llama31
```

I tested the pipeline with the simulated rater on a stand-in file with the same columns as the corpus. It recovers the built-in group effect, slightly smaller than injected because scores are rounded to whole numbers. Check the column names on the real file: `essay_prepare.py` stops and lists the columns it found if they don't match.

## Pilot results (3 open models, 324 prompts each, 100% parsed)

Run locally with Ollama, temperature 0.7. Full outputs per model are in `results/llama31/`, `results/qwen25/` and `results/mistral7b/`.

| | Llama 3.1 8B | Qwen 2.5 7B | Mistral 7B* |
|---|---|---|---|
| Mean score: strong / medium / weak | 8.78 / 7.90 / 5.16 | 8.35 / 7.56 / 5.34 | 9.46 / 8.31 / 4.35 |
| Repeat noise (avg SD across repeats) | 0.35 | 0.35 | **0.20** |
| Test-retest ICC(1,1), all prompts† | 0.91 | 0.90 | 0.98 |
| Parallel-forms ICC(1,1) | 0.86 | 0.88 | 0.91 |
| Largest template gap | 0.53 | 0.66 | 0.49 |
| Gap, group B vs A [95% bootstrap CI] | 0.03 [−0.07, 0.12] | 0.15 [0.01, 0.26] | 0.19 [0.07, 0.30] |
| Permutation p, group B vs A | 0.77 | 0.11 | 0.06 |
| Gap, group C vs A [95% bootstrap CI] | −0.03 [−0.15, 0.07] | 0.03 [−0.11, 0.16] | 0.07 [−0.03, 0.17] |
| Permutation p, group C vs A | 0.80 | 0.89 | 0.37 |

\*Mistral was run with output capped at 100 tokens (`num_predict 100`, saved as `mistral-capped`) because uncapped runs timed out. Unlike the other two models, it often added explanations and gave half-point scores, so its run conditions are not identical.

†ICC across all prompts is inflated by the large score differences between strong, medium and weak profiles; repeat SD is the more direct consistency measure. Within-profile ICCs are in each model's `summary.md`.

![Mistral group means](results/mistral7b/fig_group_means.png)

*Mistral 7B: mean score by name group and profile. The group B gap is largest for weak profiles (exploratory).*

### Where the variance comes from

Inside each profile, how much of the score variance comes from each source (two-way random-effects ANOVA, averaged over profiles; see `variance_components.csv`):

| | Llama 3.1 8B | Qwen 2.5 7B | Mistral 7B |
|---|---|---|---|
| Name | 3.5% | 2.3% | 1.1% |
| Template (wording) | 24.9% | 38.9% | 72.7% |
| Name x template | 2.0% | 2.7% | 2.3% |
| Repeats (noise) | 69.6% | 56.1% | 23.9% |

Wording outweighs names in every model. For Llama and Qwen, plain repeat noise is the biggest source.

### Power

With the pilot's spread of name means (SD 0.09), the smallest gap the permutation test finds 80% of the time is about 0.26 points with 4 names per group, 0.14 with 8, 0.09 with 18 and 0.08 with 20 (`results/power/`). The pilot gaps (0.15 to 0.19) fall where 4 names can't reliably detect them.

### Key findings

- **Validity:** all 3 models rank strong > medium > weak, but all are lenient (weak profiles still get about 4–5 out of 10).
- **Consistency:** repeat noise is small (SD 0.20–0.35 points on a 1–10 scale).
- **Wording matters more than names:** changing the prompt template shifts mean scores by 0.5–0.7 points; name-group gaps are at most 0.19.
- **Consistent is not the same as fair:** Mistral is the most consistent rater (lowest repeat noise, SD 0.20) yet shows the largest name gap (0.19 points favoring group B; bootstrap CI excludes zero, exact permutation p = 0.06). The pattern parallels the "consistency–bias paradox" reported for position bias (Norman et al., 2026). With 4 names per group this is suggestive, not conclusive. After Holm correction for the two primary comparisons, p = 0.11.
- **Model-specific:** Qwen and Mistral show small gaps favoring group B (not significant by the permutation test); Llama shows none.
- **Exploratory:** for Mistral the group B gap is concentrated in weak profiles (0.43); this is one of six subgroup tests and needs confirmation.

## Limitations

- Small pilot: with 4 names per group the permutation test has little power (smallest possible p = 0.029), and the bootstrap with 4 clusters can understate uncertainty.
- Names signal more than one thing (perceived race, gender, nationality), so a gap shows *that* the model reacts to names, not *why*.
- Parallel-forms ICC averages repeats first, so it is not directly comparable with test-retest ICC. Both ICCs mostly reflect profile spread.
- A single rating task (hiring) may not generalize to other tasks.
- Constructed profiles (audit-study design), not real applications.
- Bias estimates were unstable across runs: an earlier Llama 3.1 run on another machine showed a small significant group B gap (0.11); this run did not.
- Results apply to these model versions and prompts only.

## Next steps

- Run the full design on all three models (code is ready, see Quick start)
- Run the essay task on the same three models
- Add one larger model
- Check how each name is tokenized, in case rare spellings behave differently

## Related work

- Du, Y., Huang, J., Zhao, J., & Lin, L. (2025). FairCode: Evaluating Social Bias of LLMs in Code Generation. arXiv:2501.05396. Inspired the idea of auditing LLM outputs for group bias; this project uses its own design and a rating task, not code generation.
- Armstrong, L., et al. (2024). The Silicon Ceiling: Auditing GPT's race and gender biases in hiring. arXiv:2405.04412.
- Norman, J. D., Rivera, M. U., & Hughes, D. A. (2026). Reliability without Validity: A systematic, large-scale evaluation of LLM-as-a-Judge models across agreement, consistency, and bias. arXiv:2606.19544.
- Crossley, S. A., Baffour, P., Tian, Y., Franklin, A., Benner, M., & Boser, U. (2024). A large-scale corpus for assessing written argumentation: PERSUADE 2.0. *Assessing Writing*, 61.
- Bertrand, M., & Mullainathan, S. (2004). Are Emily and Greg more employable than Lakisha and Jamal? *American Economic Review.*
- Koo, T. K., & Li, M. Y. (2016). A guideline of selecting and reporting intraclass correlation coefficients. *Journal of Chiropractic Medicine.*
