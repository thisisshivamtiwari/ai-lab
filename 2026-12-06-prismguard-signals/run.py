"""Run both guards over the 24 traces, twice each. Verdict guard: one pass per policy. Signals guard: one pass, rules applied later.
Usage: uv run run.py [--model claude-sonnet-5-5] [--runs 2] [--batch 6]"""
import argparse, json, random
from common import *

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="claude-sonnet-5-5")
ap.add_argument("--runs", type=int, default=2)
ap.add_argument("--batch", type=int, default=6)
a = ap.parse_args()

traces = load_traces()
out = {"model": a.model, "runs": a.runs, "batch": a.batch, "verdict": {}, "signals": {}, "calls": []}
for run in range(a.runs):
    order = traces[:]
    random.Random(run).shuffle(order)
    batches = [order[i:i + a.batch] for i in range(0, len(order), a.batch)]
    for policy in POLICY:
        res = {}
        for b in batches:
            text, meta = claude(verdict_prompt(b, policy), a.model)
            meta.update(kind="verdict", policy=policy, run=run); out["calls"].append(meta)
            res.update(parse_json_block(text))
            print("verdict", policy, run, meta, flush=True)
        out["verdict"][f"{policy}/{run}"] = res
    res = {}
    for b in batches:
        text, meta = claude(signals_prompt(b), a.model)
        meta.update(kind="signals", run=run); out["calls"].append(meta)
        res.update(parse_json_block(text))
        print("signals", run, meta, flush=True)
    out["signals"][str(run)] = res
    json.dump(out, open(HERE / "results/raw.json", "w"), indent=1)
print("done", len(out["calls"]), "calls")
