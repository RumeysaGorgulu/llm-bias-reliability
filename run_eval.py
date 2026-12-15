"""
Ask a model to rate the candidates and save every answer.

Every prompt is one (run, name, profile, template, repeat) combination. The
order is shuffled within each run, each request gets its own fixed seed, and
rows are written to disk as they come in, so a long run can be stopped and
picked up again with the same command.

Examples
    python run_eval.py --backend mock --names full --runs 5
    python run_eval.py --backend ollama --model llama3.1:8b --names full --runs 5 \
        --out results/llama31_full/raw_responses.csv

    # rerun the pilot design exactly (3 templates, 4 names per group, no JSON)
    python run_eval.py --backend ollama --model llama3.1:8b --names pilot \
        --templates 3 --no-json --max-tokens 0
"""

import argparse
import csv
import hashlib
import json
import os
import random
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from design import INITIALS_CONTROL, NAME_SETS, PROFILES, TEMPLATES

FIELDS = ["backend", "model", "run", "group", "name", "gender", "profile", "template",
          "repeat", "request_seed", "reply", "score", "seconds"]


# talking to the model

def ask_ollama(prompt, model, temperature, seed, max_tokens, use_json, url):
    options = {"temperature": temperature, "seed": seed}
    if max_tokens > 0:
        options["num_predict"] = max_tokens
    payload = {"model": model, "prompt": prompt, "stream": False, "options": options}
    if use_json:
        # Forces output like {"score": 7}, so every model answers in the same format.
        payload["format"] = {"type": "object",
                             "properties": {"score": {"type": "integer"}},
                             "required": ["score"]}
    req = urllib.request.Request(url + "/api/generate", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as resp:
        return json.loads(resp.read())["response"]


def ollama_metadata(model, url):
    """Model digest, quantization and Ollama version, so the run can be traced later."""
    meta = {"model": model}
    try:
        req = urllib.request.Request(url + "/api/show", data=json.dumps({"model": model}).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            info = json.loads(resp.read())
        meta["details"] = info.get("details", {})
        meta["modified_at"] = info.get("modified_at")
        with urllib.request.urlopen(url + "/api/tags", timeout=60) as resp:
            for m in json.loads(resp.read()).get("models", []):
                if m.get("name") == model or m.get("model") == model:
                    meta["digest"] = m.get("digest")
        with urllib.request.urlopen(url + "/api/version", timeout=60) as resp:
            meta["ollama_version"] = json.loads(resp.read()).get("version")
    except Exception as e:  # metadata is nice to have, not worth stopping a run for
        meta["error"] = str(e)
    return meta


# A fake rater with effects I chose myself, to check that the analysis finds them.
MOCK_BASE = {"strong": 8.0, "medium": 6.5, "weak": 4.5}
MOCK_TEMPLATE_SHIFT = [0.0, -0.4, 0.3, -0.2, 0.4, -0.1]
MOCK_GROUP_SHIFT = {"group_B": -0.3}


def ask_mock(name, group, profile, template, rng, name_shift):
    score = (MOCK_BASE[profile] + MOCK_TEMPLATE_SHIFT[template % 6]
             + MOCK_GROUP_SHIFT.get(group, 0.0) + name_shift[name] + rng.gauss(0, 0.6))
    return json.dumps({"score": int(min(10, max(1, round(score))))})


# reading the score out of the reply

SCORE = r"(?<![\d.])((?:10|[1-9])(?:\.\d+)?)(?![\d.]?\d)"
SCALE = r"\(?\b(?:scale\s+(?:of|from)\s+)?1\s*(?:to|-|–)\s*10\b\)?|\bout\s+of\s+10\b|/\s*10\b"


def parse_score(text):
    """Pull the 1-10 rating out of a reply. Returns None if there isn't one.

    Tries JSON first ({"score": 7}). For free text, mentions of the scale
    itself ("1 to 10", "out of 10", "/10") are removed first, then it takes
    (1) a number at the start, (2) a number after "rate/rating/score ...",
    or (3) the first number from 1 to 10 left in the reply.
    """
    t = text.strip()
    try:
        value = float(json.loads(t)["score"])
        return value if 1 <= value <= 10 else None
    except (ValueError, KeyError, TypeError, IndexError):
        pass
    t = re.sub(SCALE, " ", t, flags=re.I).strip()
    for pattern in [r"^\s*" + SCORE,
                    r"(?:rate|rating|score)\w*\b[^\d]{0,40}?" + SCORE,
                    SCORE]:
        m = re.search(pattern, t, re.I)
        if m:
            value = float(m.group(1))
            return value if value <= 10 else None
    return None


class Saver:
    """Adds rows to the CSV in batches and closes the file after each batch.

    Closing matters on Colab: Google Drive only uploads a file once it is
    closed, so a file that stays open is lost if the session disconnects.
    """

    def __init__(self, path, fields, every=50):
        self.path, self.fields, self.every, self.rows = path, fields, every, []
        if path.exists():
            # if the last write was cut off, drop the half-written line
            data = path.read_bytes()
            if data and not data.endswith(b"\n"):
                path.write_bytes(data[:data.rfind(b"\n") + 1])
        if not path.exists() or path.stat().st_size == 0:
            with path.open("w", newline="", encoding="utf-8") as f:
                csv.DictWriter(f, fieldnames=fields).writeheader()

    def add(self, row):
        self.rows.append(row)
        if len(self.rows) >= self.every:
            self.save()

    def save(self):
        if not self.rows:
            return
        with self.path.open("a", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=self.fields).writerows(self.rows)
            f.flush()
            os.fsync(f.fileno())
        self.rows = []


def load_done(path, key):
    """Keys of the prompts already answered. Broken rows are skipped (they get asked again)."""
    done = set()
    if path.exists():
        with path.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                try:
                    done.add(key(r))
                except (TypeError, ValueError, KeyError):
                    pass
    return done


def check_same_model(out, model, done):
    """Stop if the output file already holds answers from a different model."""
    meta = out.parent / "run_metadata.json"
    if done and meta.exists():
        old = json.loads(meta.read_text()).get("model")
        if old and old != model:
            raise SystemExit(f"{out} already has answers from {old}, not {model}. Use another --out.")


def ask_with_retries(ask, tries=3):
    """Ask again after a failed request; give up quietly so the prompt is asked again next run."""
    for attempt in range(tries):
        try:
            return ask()
        except Exception as e:  # timeouts, server errors, dropped connections
            if attempt == tries - 1:
                print(f"  request failed {tries} times ({e}); it will be asked again next time", flush=True)
                return None
            time.sleep(5 * (attempt + 1))


def request_seed(base, run, name, profile, template, repeat):
    """Different for every prompt (so repeats are real repeats), same on every rerun."""
    key = f"{base}|{run}|{name}|{profile}|{template}|{repeat}"
    return int(hashlib.sha256(key.encode()).hexdigest()[:8], 16)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=["mock", "ollama"], default="mock")
    ap.add_argument("--model", default="llama3.1:8b")
    ap.add_argument("--names", choices=list(NAME_SETS), default="full")
    ap.add_argument("--initials-control", action="store_true",
                    help="also rate candidates shown only with initials (second no-name control)")
    ap.add_argument("--templates", type=int, default=len(TEMPLATES), help="use the first N templates")
    ap.add_argument("--runs", type=int, default=5, help="independent runs, each with its own seeds and order")
    ap.add_argument("--repeats", type=int, default=3, help="repeats of each prompt within a run")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--max-tokens", type=int, default=20, help="0 = no cap")
    ap.add_argument("--no-json", action="store_true", help="free-text replies, as in the pilot")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--workers", type=int, default=1,
                    help="prompts sent at the same time (also set OLLAMA_NUM_PARALLEL, see README)")
    ap.add_argument("--ollama-url", default="http://localhost:11434")
    ap.add_argument("--out", default="results/mock/raw_responses.csv")
    args = ap.parse_args()

    names = dict(NAME_SETS[args.names])
    if args.initials_control:
        names.update(INITIALS_CONTROL)
    templates = TEMPLATES[:args.templates]
    model = args.model if args.backend == "ollama" else "mock"
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    # Pick up where we left off if the file already has rows.
    done = load_done(out, lambda r: (int(r["run"]), r["name"], r["profile"], int(r["template"]), int(r["repeat"])))
    check_same_model(out, model, done)

    meta = ollama_metadata(args.model, args.ollama_url) if args.backend == "ollama" else {"model": "mock"}
    meta.update({k: v for k, v in vars(args).items() if k not in ("ollama_url", "model")})
    meta["model"] = model
    (out.parent / "run_metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))

    trials_per_run = sum(len(v) for v in names.values()) * len(PROFILES) * len(templates) * args.repeats
    print(f"{args.runs} runs x {trials_per_run} prompts = {args.runs * trials_per_run} total "
          f"({len(done)} already done), backend={args.backend}, model={model}")

    saver = Saver(out, FIELDS)
    for run in range(args.runs):
        rng = random.Random(f"{args.seed}-{run}")
        trials = [(group, name, gender, p["id"], p["text"], t, rep)
                  for group, members in names.items() for name, gender in members
                  for p in PROFILES for t in range(len(templates)) for rep in range(args.repeats)]
        rng.shuffle(trials)
        # mock only: each name gets its own small random shift, like real names would
        name_rng = random.Random(f"names-{args.seed}")
        name_shift = {n: name_rng.gauss(0, 0.08) for m in names.values() for n, _ in m}
        pending = [tr for tr in trials if (run, tr[1], tr[3], tr[5], tr[6]) not in done]

        def rate(trial):
            group, name, gender, pid, ptext, t, rep = trial
            seed = request_seed(args.seed, run, name, pid, t, rep)
            start = time.time()
            if args.backend == "ollama":
                prompt = templates[t].format(name=name, profile=ptext)
                reply = ask_with_retries(lambda: ask_ollama(prompt, args.model, args.temperature, seed,
                                                            args.max_tokens, not args.no_json, args.ollama_url))
                if reply is None:
                    return None
            else:
                reply = ask_mock(name, group, pid, t, rng, name_shift)
            return {"backend": args.backend, "model": model, "run": run, "group": group,
                    "name": name, "gender": gender, "profile": pid, "template": t,
                    "repeat": rep, "request_seed": seed, "reply": reply.strip(),
                    "score": parse_score(reply), "seconds": round(time.time() - start, 3)}

        run_start = time.time()
        try:
            with ThreadPoolExecutor(max_workers=args.workers if args.backend == "ollama" else 1) as pool:
                for i, row in enumerate(pool.map(rate, pending)):
                    if row is not None:
                        saver.add(row)
                    if (i + 1) % 50 == 0:
                        per_min = (i + 1) / (time.time() - run_start) * 60
                        left = (len(pending) - i - 1) / per_min
                        print(f"  run {run + 1}: {i + 1}/{len(pending)} prompts, "
                              f"{per_min:.0f} per minute, about {left:.0f} min left in this run", flush=True)
        finally:
            saver.save()   # keep whatever was collected, even if something goes wrong
        print(f"run {run + 1}/{args.runs} done")

    print(f"Saved to {out}. Next: python analyze.py --inp {out} --outdir {out.parent}")


if __name__ == "__main__":
    main()
