"""
Pick a balanced sample of real essays from PERSUADE 2.0.

Download the corpus CSV first (links in the PERSUADE 2.0 GitHub README:
https://github.com/scrosseye/persuade_corpus_2.0) and put it in data/.
The data folder is in .gitignore, so the corpus isn't committed.

By default this takes the two independent-writing prompts with the most
essays and draws the same number of essays at every human score (1-6), so
the model is tested on weak and strong essays alike.

Usage
    python essay_prepare.py --csv data/persuade_2.0_human_scores_demo_id_github.csv
    python essay_prepare.py --csv data/... --prompts "Phones and driving" "Car-free cities" --per-score 8
"""

import argparse
import re
from pathlib import Path

import pandas as pd

from essay_design import PLACEHOLDERS

ID_COLUMNS = ["essay_id_comp", "essay_id"]
DEMOGRAPHICS = ["gender", "grade_level", "ell_status", "race_ethnicity",
                "economically_disadvantaged", "student_disability_status"]


def clean(text):
    for tag, word in PLACEHOLDERS.items():
        text = text.replace(tag, word)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--task", default="Independent", help="'Independent' or 'Text dependent'; '' for both")
    ap.add_argument("--prompts", nargs="*", help="prompt names to use (default: the 2 largest)")
    ap.add_argument("--per-score", type=int, default=5, help="essays per human score per prompt")
    ap.add_argument("--max-words", type=int, default=600, help="skip longer essays to keep prompts short")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default="data/essay_sample.csv")
    args = ap.parse_args()

    df = pd.read_csv(args.csv, low_memory=False)
    id_col = next((c for c in ID_COLUMNS if c in df), None)
    needed = {"full_text", "holistic_essay_score", "prompt_name"}
    if id_col is None or not needed <= set(df.columns):
        raise SystemExit(f"Expected columns {sorted(needed)} and one of {ID_COLUMNS}.\n"
                         f"This file has: {list(df.columns)}")

    # the training-set file has one row per argument element; keep one row per essay
    df = df.drop_duplicates(id_col).rename(columns={id_col: "essay_id"})
    if args.task and "task" in df:
        df = df[df["task"].str.lower() == args.task.lower()]
    df["word_count"] = df["full_text"].str.split().str.len()
    df = df[df["word_count"] <= args.max_words]

    prompts = args.prompts or df["prompt_name"].value_counts().index[:2].tolist()
    parts = []
    for prompt in prompts:
        sub = df[df["prompt_name"] == prompt]
        for score in range(1, 7):
            pool = sub[sub["holistic_essay_score"] == score]
            take = min(args.per_score, len(pool))
            if take < args.per_score:
                print(f"  note: only {take} essays with score {score} for '{prompt}'")
            parts.append(pool.sample(take, random_state=args.seed))
    sample = pd.concat(parts)

    keep = ["essay_id", "prompt_name", "holistic_essay_score", "word_count"] + \
           [c for c in DEMOGRAPHICS if c in sample]
    sample = sample[keep + ["full_text"]].rename(columns={"holistic_essay_score": "human_score"})
    sample["text"] = sample.pop("full_text").map(clean)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sample.to_csv(out, index=False)
    print(f"{len(sample)} essays from {len(prompts)} prompt(s): {prompts}")
    print(sample.groupby(["prompt_name", "human_score"]).size().unstack(fill_value=0).to_string())
    print(f"Saved to {out}")


if __name__ == "__main__":
    main()
