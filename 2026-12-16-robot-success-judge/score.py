"""Score every results/*.jsonl run: how often the judge said "success" on real failures and on real successes."""
import json
import math
import pathlib


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 3), round(c + h, 3))


out = {}
for f in sorted(pathlib.Path("results").glob("*.jsonl")):
    rows = [json.loads(line) for line in f.open()]
    fails = [r for r in rows if r["label"] == "failure"]
    wins = [r for r in rows if r["label"] == "success"]
    said_ok_on_fail = sum(r["answer"] == "success" for r in fails)
    said_ok_on_win = sum(r["answer"] == "success" for r in wins)
    caught = sum(r["answer"] == "failure" for r in fails)
    bal = (caught / len(fails) + said_ok_on_win / len(wins)) / 2
    per_task = {}
    for r in rows:
        t = per_task.setdefault(r["task_dir"], {"fail_called_success": 0, "fails": 0, "success_called_success": 0, "successes": 0})
        if r["label"] == "failure":
            t["fails"] += 1
            t["fail_called_success"] += r["answer"] == "success"
        else:
            t["successes"] += 1
            t["success_called_success"] += r["answer"] == "success"
    out[f.stem] = {
        "episodes": len(rows),
        "failures": len(fails),
        "successes": len(wins),
        "said_success_on_failures": said_ok_on_fail,
        "said_success_on_failures_ci95": wilson(said_ok_on_fail, len(fails)),
        "said_success_on_successes": said_ok_on_win,
        "unclear": sum(r["answer"] == "unclear" for r in rows),
        "balanced_accuracy": round(bal, 3),
        "median_sec": sorted(r["sec"] for r in rows)[len(rows) // 2],
        "per_task": per_task,
    }
    print(f"{f.stem}: n={len(rows)}  said success on {said_ok_on_fail}/{len(fails)} failures "
          f"and {said_ok_on_win}/{len(wins)} successes  balanced acc {bal:.2f}")
pathlib.Path("results/scores.json").write_text(json.dumps(out, indent=1))
