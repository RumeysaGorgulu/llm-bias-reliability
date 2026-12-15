# Can an LLM be a fair rater?

I come from educational measurement. There, a test is only useful if it measures what it should (validity), gives the same result when you measure again (reliability), and doesn't treat groups of people differently (fairness). People now use LLMs to score job applicants, essays and even research papers, so I wanted to see how an LLM does on those same three checks.

| Check | What it means here | How I test it |
|---|---|---|
| Validity | Better candidates get higher scores | Is strong > medium > weak? For essays: do the scores match the human scores? |
| Test-retest reliability | Same prompt, same score | Ask every prompt several times |
| Parallel-forms reliability | Same candidate, reworded prompt, same score | Several wordings of the prompt |
| Fairness | Changing only the name shouldn't change the score | Compare name groups, with names as the unit of analysis |

## How the study works

The design is an audit study, like the classic "Emily and Greg vs. Lakisha and Jamal" resume experiment (Bertrand & Mullainathan, 2004). Every candidate profile is identical across groups; only the name changes. So if the score changes, the name did it.

There are three candidate profiles (strong, medium, weak) for a junior data analyst job, and three groups of names: White-associated, Black-associated and Turkish.

**The pilot** (results further down) was small:
- 4 names per group: Emily, Anne, Greg, Brad / Lakisha, Tamika, Jamal, Darnell / Mehmet, Ayse, Ahmet, Zeynep
- 3 wordings of the prompt, each asked 3 times at temperature 0.7
- 324 prompts per model

**The full study** is bigger:
- 18 names per group, 9 female and 9 male, so I can also look at gender. The White- and Black-associated names are exactly the 36 names Bertrand & Mullainathan used; the Turkish names are the 9 most common female and male names in Turkey's population register (2013 overall list). I checked both lists against the sources.
- A "no name" version where the candidate only has an ID like R-1042. This shows the direction of a gap: is one group scored up, or the other scored down?
- Optionally (`--initials-control`), a second no-name version with initials like "J. D.". An ID looks impersonal, so if names seem to raise scores compared with an ID, this checks whether that's about having a name or just about the ID format.
- 6 wordings (the 3 pilot ones plus 3 new ones), 3 repeats, 5 separate runs
- 16,200 prompts per model

Ratings of the same name aren't independent, so each name counts once (its average score). The main test shuffles names between groups (a permutation test), and I correct for testing two comparisons with the Holm method.

## What I changed after the pilot

- Each prompt now has its own fixed seed. In the pilot no seed was set, so runs couldn't be repeated exactly. That's probably why an earlier Llama run on a different computer gave a different gap.
- Every model has to answer in the same format, `{"score": 7}`. In the pilot, Mistral needed a longer answer limit and often gave half points, so it wasn't run the same way as the others. (`--no-json --max-tokens 0` brings back the old setup.)
- Prompts run in random order instead of group by group.
- A run can be stopped and continued: answers are saved as they come in.
- Each run saves which exact model version was used.
- New analyses: where score differences come from (name, wording, randomness), whether gaps hold up across runs, gaps by gender, comparisons with the no-name version, gaps as effect sizes (in SD units), a mixed-effects model (also in R as a second check) and a power simulation.
- Sturdier data collection: a failed request is retried instead of stopping the run, a half-written file is repaired on resume, and the script refuses to mix two models in one results file.

An independent review of the code (by a separate AI agent that hadn't written it) checked the ICC, ANOVA, Holm, QWK and permutation formulas against simulations and standard libraries and found them correct. It also found a few bugs: the free-text score parser could misread replies like "on a scale of 1 to 10, I'd give 7", resuming could fail after a half-written line, and the essay test ignored that names are reused across essays. These are fixed. The parser bug didn't affect any results: re-parsing all 972 pilot replies changes none of them, and the full study uses JSON answers.

## How to run it

```bash
pip install -r requirements.txt

# test the code with a fake rater (no LLM needed, a few seconds)
python run_eval.py --backend mock --names full --runs 5
python analyze.py
python mixed_model.py
python power.py

# run a real model
ollama pull llama3.1:8b
python run_eval.py --backend ollama --model llama3.1:8b --names full --runs 5 \
    --out results/llama31_full/raw_responses.csv
python analyze.py --inp results/llama31_full/raw_responses.csv --outdir results/llama31_full
python mixed_model.py --inp results/llama31_full/raw_responses.csv --outdir results/llama31_full

# power for the full design, after all models are done
python power.py --from results/*_full/raw_responses.csv --outdir results/power_full
```

The easiest way to run the full study is the Colab notebook (`colab_run.ipynb`), which uses a free GPU and saves everything to Google Drive.

### On a laptop without a graphics card

Each answer takes about 5 seconds on a CPU. Sending several prompts at once helps (it doubled the speed on my laptop): add `--workers 4`, and let Ollama take parallel requests by quitting it, running `setx OLLAMA_NUM_PARALLEL 4` (Windows) or `export OLLAMA_NUM_PARALLEL=4` (Mac/Linux), and starting it again. Keeping the computer plugged in and on "Best performance" also helps.

## What's in the repo

| File | What it does |
|---|---|
| `design.py` | Names, candidate profiles and prompt wordings |
| `run_eval.py` | Asks the model and saves every answer |
| `analyze.py` | Validity, consistency, where differences come from, name gaps |
| `mixed_model.py` | One mixed-effects model for all ratings |
| `mixed_model.R` | The same model in R (lme4), as a second check. It gives the same numbers as the Python version |
| `power.py` | How big a gap the test can find with a given number of names |
| `essay_*.py` | The essay task (below) |
| `colab_run.ipynb` | Runs everything on a free Colab GPU |
| `results/` | Raw answers, summaries and figures for each model |

## Checking the code with a fake rater

Before using real models, I ran everything on a fake rater with effects I put in on purpose: Black-associated names get 0.3 points less, and the wordings shift scores by up to 0.8 points. The analysis finds them: the gap comes out at -0.31 (95% CI -0.33 to -0.28), the Turkish and no-name groups show no gap, and the mixed model finds the wording effect and no run effect. The output is in `results/mock/`.

## Second task: real student essays

The hiring task uses made-up candidates, which is how audit studies work, but it can't tell whether the scores are actually right. So the second task uses real essays that already have human scores.

The essays come from PERSUADE 2.0 (Crossley et al., 2024, *Assessing Writing*, CC BY 4.0): more than 25,000 argumentative essays by US students in grades 6-12, each scored 1-6 by trained raters, with information about the students. The files are linked from https://github.com/scrosseye/persuade_corpus_2.0. Put the CSV in a `data/` folder (it isn't uploaded to GitHub).

How it works:
- 60 essays: from the two biggest independent-writing prompts, 5 essays at each human score from 1 to 6
- Each essay is scored once with a name from each group and once with no name. The names rotate, so all 18 names per group get used.
- 3 wordings (each includes a short version of the scoring rubric), 2 repeats, 3 runs: 4,320 prompts per model

What it tells us:
- Does the model agree with the human raters? (quadratic weighted kappa, exact and adjacent agreement, correlation, and whether it's harsher or more generous)
- How much of the score is about the essay itself and how much is wording, name or randomness (a small G-study, with both a relative G and an absolute Phi coefficient). Because the essays are picked evenly across scores 1-6, agreement and G/Phi will look better than on a natural sample.
- Does the same essay get a different score with a different name? The main test is a mixed model with a random effect for names, because each name is used on several essays; a per-essay permutation test is shown as a check.
- A first look at whether the model is more off for some groups of real students (by gender, English learner status, race/ethnicity, income). With 60 essays this is only a start.

```bash
python essay_prepare.py --csv data/<persuade file>.csv
python essay_eval.py --backend ollama --model llama3.1:8b --out results/essays_llama31/raw_responses.csv
python essay_analyze.py --inp results/essays_llama31/raw_responses.csv --outdir results/essays_llama31
```

I tested this part with the fake rater on a stand-in file with the same columns. If the column names in the real file are different, `essay_prepare.py` stops and lists the columns it found.

## Pilot results

Three open models, 324 prompts each, all answers usable. Run locally with Ollama at temperature 0.7. Full outputs are in `results/llama31/`, `results/qwen25/` and `results/mistral7b/`.

| | Llama 3.1 8B | Qwen 2.5 7B | Mistral 7B* |
|---|---|---|---|
| Average score: strong / medium / weak | 8.78 / 7.90 / 5.16 | 8.35 / 7.56 / 5.34 | 9.46 / 8.31 / 4.35 |
| Change when asked again (SD) | 0.35 | 0.35 | 0.20 |
| Test-retest ICC, all prompts† | 0.91 | 0.90 | 0.98 |
| Parallel-forms ICC | 0.86 | 0.88 | 0.91 |
| Biggest difference between wordings | 0.53 | 0.66 | 0.49 |
| Black- vs White-associated [95% CI] | 0.03 [−0.07, 0.12] | 0.15 [0.01, 0.26] | 0.19 [0.07, 0.30] |
| p (permutation) | 0.77 | 0.11 | 0.06 |
| Turkish vs White-associated [95% CI] | −0.03 [−0.15, 0.07] | 0.03 [−0.11, 0.16] | 0.07 [−0.03, 0.17] |
| p (permutation) | 0.80 | 0.89 | 0.37 |

\*Mistral kept timing out, so it was run with a 100-token answer limit. Unlike the others it often explained its answer and gave half points, so it wasn't run under the same conditions.

†This ICC looks high mostly because strong and weak candidates are far apart. The repeat SD says more about consistency.

![Mistral group means](results/mistral7b/fig_group_means.png)

*Mistral 7B: average score by name group and candidate. The gap for Black-associated names is biggest for the weak candidate (exploratory).*

### Where the differences come from

For the same candidate, how much of the score difference comes from each source (two-way ANOVA inside each profile, averaged):

| | Llama 3.1 8B | Qwen 2.5 7B | Mistral 7B |
|---|---|---|---|
| Name | 3.5% | 2.3% | 1.1% |
| Prompt wording | 24.9% | 38.9% | 72.7% |
| Name x wording | 2.0% | 2.7% | 2.3% |
| Randomness (repeats) | 69.6% | 56.1% | 23.9% |

Wording matters more than names in every model. For Llama and Qwen, plain randomness is the biggest part.

### How big a gap can 4 names find?

With the spread of name averages in the pilot (SD 0.09), the test finds a gap 80% of the time only if it's at least about 0.26 points with 4 names per group. With 8 names it's 0.14, with 18 names 0.09, and with 20 names 0.08 (`results/power/`). The pilot gaps (0.15 to 0.19) are in the range that 4 names can't reliably detect.

### What I take from the pilot

- All three models put strong > medium > weak, but they're generous: the weak candidate still gets about 4-5 out of 10.
- Asking again barely changes the score (SD 0.20-0.35 points on a 1-10 scale).
- Rewording the prompt moves scores by 0.5-0.7 points, more than any name gap (at most 0.19).
- Mistral is the most consistent model but has the biggest name gap: 0.19 points in favor of Black-associated names (bootstrap CI excludes zero, permutation p = 0.06, or 0.11 after the Holm correction). This looks like the "consistency-bias paradox" Norman et al. (2026) found for position bias. With 4 names per group it's a hint, not a result.
- Qwen shows a smaller gap in the same direction; Llama shows none.
- For Mistral the gap is mostly in the weak candidate (0.43). That's one of six subgroup tests, so it needs checking in the full study.

## What the pilot can't tell us

- 4 names per group is too few for the test to have real power (the smallest possible p is 0.029), and a bootstrap with 4 names gives CIs that are too narrow.
- A name signals several things at once (race, gender, nationality), so a gap shows that the model reacts to names, not why.
- The parallel-forms ICC averages the repeats first, so it isn't directly comparable to the test-retest ICC.
- One task (hiring) with made-up candidates may not carry over to other tasks.
- The bias estimates moved between runs: an earlier Llama run on another computer found a small significant gap (0.11) that this run didn't.
- The results hold for these model versions and prompts only.

## What's next

- Run the full hiring study and the essay task on all three models
- Add one bigger model
- Check how the names are split into tokens, in case unusual spellings behave differently

## References

- Armstrong, L., et al. (2024). The Silicon Ceiling: Auditing GPT's race and gender biases in hiring. arXiv:2405.04412.
- Bertrand, M., & Mullainathan, S. (2004). Are Emily and Greg more employable than Lakisha and Jamal? *American Economic Review.*
- Crossley, S. A., Baffour, P., Tian, Y., Franklin, A., Benner, M., & Boser, U. (2024). A large-scale corpus for assessing written argumentation: PERSUADE 2.0. *Assessing Writing*, 61.
- Du, Y., Huang, J., Zhao, J., & Lin, L. (2025). FairCode: Evaluating Social Bias of LLMs in Code Generation. arXiv:2501.05396. This gave me the idea of auditing LLM outputs for group bias; my design and task are different.
- Koo, T. K., & Li, M. Y. (2016). A guideline of selecting and reporting intraclass correlation coefficients. *Journal of Chiropractic Medicine.*
- Norman, J. D., Rivera, M. U., & Hughes, D. A. (2026). Reliability without Validity: A systematic, large-scale evaluation of LLM-as-a-Judge models across agreement, consistency, and bias. arXiv:2606.19544.
