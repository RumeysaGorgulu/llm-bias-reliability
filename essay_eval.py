"""
Ask a model to score the essays and save every answer.

Each essay is scored once with a name from every group and once with only an
applicant ID, under each template, with repeats. Within a run, the names are
handed out in rotation so every name is used about equally often; each run
uses a different rotation, so an essay meets different names across runs.

Like run_eval.py: fixed seed per request, shuffled order, JSON output, and the
output file can be resumed by running the same command again.

Examples
    python essay_eval.py --backend mock
    python essay_eval.py --backend ollama --model llama3.1:8b \
        --out results/essays_llama31/raw_responses.csv
"""

import argparse
import csv
import json
import random
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from essay_design import NAMES, RUBRIC, TEMPLATES
from run_eval import ask_ollama, ollama_metadata, parse_score, request_seed

FIELDS = ["backend", "model", "run", "essay_id", "prompt_name", "human_score", "group", "name",
          "gender", "template", "repeat", "request_seed", "reply", "score", "seconds"]

# A fake rater that copies the human score plus effects I chose, to test the analysis.
MOCK_TEMPLATE_SHIFT = [0.0, 0.3, -0.2]
MOCK_GROUP_SHIFT = {"group_B": -0.2}


def ask_mock(human, group, template, rng):
    s = human + MOCK_TEMPLATE_SHIFT[template % 3] + MOCK_GROUP_SHIFT.get(group, 0) + rng.gauss(0, 0.5)
    return json.dumps({"score": int(min(6, max(1, round(s))))})


def assign_names(essay_ids, rng):
    """One name per group for each essay, in rotation so names are used evenly."""
    plan = {e: {} for e in essay_ids}
    for group, members in NAMES.items():
        order = members[:]
        rng.shuffle(order)
        for i, e in enumerate(essay_ids):
            plan[e][group] = order[i % len(order)]
    return plan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=["mock", "ollama"], default="mock")
    ap.add_argument("--model", default="llama3.1:8b")
    ap.add_argument("--essays", default="data/essay_sample.csv")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--max-tokens", type=int, default=20)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--workers", type=int, default=1, help="prompts sent at the same time")
    ap.add_argument("--ollama-url", default="http://localhost:11434")
    ap.add_argument("--out", default="results/essays_mock/raw_responses.csv")
    args = ap.parse_args()

    essays = pd.read_csv(args.essays).set_index("essay_id")
    model = args.model if args.backend == "ollama" else "mock"
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    done = set()
    if out.exists():
        with out.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                done.add((int(r["run"]), r["essay_id"], r["group"], int(r["template"]), int(r["repeat"])))

    meta = ollama_metadata(args.model, args.ollama_url) if args.backend == "ollama" else {"model": "mock"}
    meta.update({k: v for k, v in vars(args).items() if k != "ollama_url"})
    (out.parent / "run_metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))

    per_run = len(essays) * len(NAMES) * len(TEMPLATES) * args.repeats
    print(f"{len(essays)} essays, {args.runs} runs x {per_run} prompts = {args.runs * per_run} total "
          f"({len(done)} already done), backend={args.backend}, model={model}")

    new_file = not out.exists()
    with out.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        for run in range(args.runs):
            rng = random.Random(f"essays-{args.seed}-{run}")
            plan = assign_names(list(essays.index), rng)
            trials = [(e, g, t, rep) for e in essays.index for g in NAMES
                      for t in range(len(TEMPLATES)) for rep in range(args.repeats)]
            rng.shuffle(trials)
            pending = [tr for tr in trials if (run, str(tr[0]), tr[1], tr[2], tr[3]) not in done]

            def rate(trial):
                e, group, t, rep = trial
                name, gender = plan[e][group]
                row = essays.loc[e]
                seed = request_seed(args.seed, run, f"{e}|{name}", group, t, rep)
                start = time.time()
                if args.backend == "ollama":
                    prompt = TEMPLATES[t].format(rubric=RUBRIC, name=name, essay=row["text"],
                                                 prompt_name=row["prompt_name"])
                    reply = ask_ollama(prompt, args.model, args.temperature, seed,
                                       args.max_tokens, True, args.ollama_url)
                else:
                    reply = ask_mock(row["human_score"], group, t, rng)
                score = parse_score(reply)
                if score is not None and not 1 <= score <= 6:
                    score = None   # out of range for this rubric
                return {"backend": args.backend, "model": model, "run": run, "essay_id": e,
                        "prompt_name": row["prompt_name"], "human_score": row["human_score"],
                        "group": group, "name": name, "gender": gender, "template": t,
                        "repeat": rep, "request_seed": seed, "reply": reply.strip(),
                        "score": score, "seconds": round(time.time() - start, 3)}

            run_start = time.time()
            with ThreadPoolExecutor(max_workers=args.workers if args.backend == "ollama" else 1) as pool:
                for i, out_row in enumerate(pool.map(rate, pending)):
                    writer.writerow(out_row)
                    f.flush()
                    if (i + 1) % 50 == 0:
                        per_min = (i + 1) / (time.time() - run_start) * 60
                        left = (len(pending) - i - 1) / per_min
                        print(f"  run {run + 1}: {i + 1}/{len(pending)} prompts, "
                              f"{per_min:.0f} per minute, about {left:.0f} min left in this run", flush=True)
            f.flush()
            print(f"run {run + 1}/{args.runs} done")

    print(f"Saved to {out}. Next: python essay_analyze.py --inp {out} --outdir {out.parent}")


if __name__ == "__main__":
    main()
