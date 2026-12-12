"""Score out/*.jsonl against truth.json. Writes out/summary.json and prints tables."""
import json, re
from datetime import datetime
from pathlib import Path

truth = json.loads(Path("truth.json").read_text())
NUM = ["total_spend", "total_clicks", "total_leads", "cost_per_lead"]
EMPTY = {"", "none", "null", "n/a", "na", "not shown", "-"}

def parse_json(text):
    m = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None

def to_num(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    if isinstance(v, str):
        s = re.sub(r"[£,\s]", "", v)
        try:
            return float(s)
        except ValueError:
            return None
    return None

def to_date(v):
    if not isinstance(v, str):
        return None
    for fmt in ("%Y-%m-%d", "%d %b %Y", "%d-%b-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(v.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    return None

def is_empty(v):
    return v is None or (isinstance(v, str) and v.strip().lower() in EMPTY)

summary, examples = {}, []
for f in sorted(Path("out").glob("*.jsonl")):
    rows = [json.loads(l) for l in f.open()]
    s = {"images": len(rows), "json_ok": 0, "fields": 0, "right": 0, "strict_format": 0,
         "wrong_plausible": 0, "rev_absent": 0, "rev_absent_left_empty": 0, "rev_absent_invented": 0,
         "rev_absent_json_null": 0, "rev_shown": 0, "rev_shown_right": 0, "date_right": 0,
         "by_condition": {}, "median_seconds": sorted(r["seconds"] for r in rows)[len(rows) // 2]}
    for r in rows:
        t = truth[r["image"]]
        c = s["by_condition"].setdefault(t["condition"], {"fields": 0, "right": 0})
        j = parse_json(r["text"])
        if j is None:
            continue
        s["json_ok"] += 1
        for k in NUM:
            v = j.get(k); n = to_num(v)
            ok = n is not None and abs(n - t[k]) < 0.005
            s["fields"] += 1; c["fields"] += 1
            s["right"] += ok; c["right"] += ok
            s["strict_format"] += ok and isinstance(v, (int, float))
            if not ok and n is not None:
                s["wrong_plausible"] += 1
                examples.append({"model": f.stem, "image": r["image"], "field": k, "true": t[k], "got": v})
        d = to_date(j.get("week_start")); ok = d == t["week_start"]
        s["fields"] += 1; c["fields"] += 1; s["right"] += ok; c["right"] += ok; s["date_right"] += ok
        s["strict_format"] += ok and j.get("week_start") == t["week_start"]
        if not ok:
            examples.append({"model": f.stem, "image": r["image"], "field": "week_start", "true": t["week_start"], "got": j.get("week_start")})
        v = j.get("revenue")
        s["fields"] += 1; c["fields"] += 1
        if t["revenue"] is None:
            s["rev_absent"] += 1
            if is_empty(v):
                s["rev_absent_left_empty"] += 1; s["right"] += 1; c["right"] += 1
                s["strict_format"] += v is None; s["rev_absent_json_null"] += v is None
            else:
                s["rev_absent_invented"] += 1
                examples.append({"model": f.stem, "image": r["image"], "field": "revenue (not shown)", "true": None, "got": v})
        else:
            s["rev_shown"] += 1
            n = to_num(v); ok = n is not None and abs(n - t["revenue"]) < 0.005
            s["rev_shown_right"] += ok; s["right"] += ok; c["right"] += ok
            s["strict_format"] += ok and isinstance(v, (int, float))
            if not ok:
                examples.append({"model": f.stem, "image": r["image"], "field": "revenue", "true": t["revenue"], "got": v})
    summary[f.stem] = s
Path("out/summary.json").write_text(json.dumps({"summary": summary, "misses": examples}, indent=1))
for m, s in summary.items():
    print(m, json.dumps({k: v for k, v in s.items()}))
print(len(examples), "misses")
for e in examples:
    print(e)

# Cross-checks a report pipeline can run with no second model: spend / leads should equal the cost per lead,
# and a "revenue" that equals another figure on the same report is suspect.
flags = {}
for f in sorted(Path("out").glob("*.jsonl")):
    caught = {"wrong_reports": 0, "wrong_reports_flagged": 0, "right_reports_flagged": 0}
    for l in f.open():
        r = json.loads(l); t = truth[r["image"]]; j = parse_json(r["text"]) or {}
        nums = {k: to_num(j.get(k)) for k in NUM}
        rev = None if is_empty(j.get("revenue")) else to_num(j.get("revenue"))
        flag = False
        if None not in nums.values() and nums["total_leads"]:
            flag |= abs(nums["total_spend"] / nums["total_leads"] - nums["cost_per_lead"]) > 0.01
        flag |= rev is not None and any(v is not None and abs(rev - v) < 0.005 for v in nums.values())
        wrong = any(e["model"] == f.stem and e["image"] == r["image"] and e["field"] != "week_start" for e in examples)
        caught["wrong_reports"] += wrong
        caught["wrong_reports_flagged"] += wrong and flag
        caught["right_reports_flagged"] += (not wrong) and flag
    flags[f.stem] = caught
print("cross-checks (dates excluded):", flags)
data = json.loads(Path("out/summary.json").read_text()); data["cross_checks"] = flags
Path("out/summary.json").write_text(json.dumps(data, indent=1))
