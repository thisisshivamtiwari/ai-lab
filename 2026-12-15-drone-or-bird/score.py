"""Score out/detections.json: what the detector called each target, by size, at the 0.5 default and a lower 0.2 cut.

A detection is "on the target" when its centre lies inside the labelled box or the box's centre lies inside it
(the labels are loose around small objects). Boxes away from the target are counted but not judged: a look at two
frames showed real parked cars in a bird clip, and only one target per frame is labelled (a flock has more birds).
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

CUTS = {"default 0.5": 0.5, "lower 0.2": 0.2}
TRUTHS = ["drone", "bird", "airplane", "helicopter"]
SIZES = [(0, 16, "<16 px"), (16, 32, "16-31 px"), (32, 64, "32-63 px"), (64, 10_000, "64+ px")]
SHOWN = ["bird", "airplane", "kite"]


def centre_in(a, b):
    cx, cy = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2
    return b[0] <= cx <= b[2] and b[1] <= cy <= b[3]


def on_target(det, box):
    return centre_in(det, box) or centre_in(box, det)


def size_bucket(box):
    side = ((box[2] - box[0]) * (box[3] - box[1])) ** 0.5
    return next(name for lo, hi, name in SIZES if lo <= side < hi)


def called(row, cut):
    hits = [d for d in row["dets"] if d["score"] >= cut and on_target(d["box"], row["box"])]
    return max(hits, key=lambda d: d["score"])["label"] if hits else "missed"


def main():
    rows = json.loads(Path("out/detections.json").read_text())
    res = {"frames": len(rows), "clips": len({r["clip"] for r in rows}), "cuts": {}}
    for cut_name, cut in CUTS.items():
        conf = {t: Counter() for t in TRUTHS}
        by_size = {t: defaultdict(lambda: [0, 0]) for t in TRUTHS}
        clip_found = defaultdict(bool)
        other_boxes = Counter()
        for r in rows:
            label = called(r, cut)
            conf[r["truth"]][label if label in SHOWN or label == "missed" else "other"] += 1
            cell = by_size[r["truth"]][size_bucket(r["box"])]
            cell[0] += label != "missed"
            cell[1] += 1
            clip_found[(r["truth"], r["clip"])] |= label != "missed"
            other_boxes[r["truth"]] += any(
                d["score"] >= cut and not on_target(d["box"], r["box"]) for d in r["dets"]
            )
        res["cuts"][cut_name] = {
            "called": {t: dict(conf[t]) for t in TRUTHS},
            "found_by_size": {t: {k: v for k, v in sorted(by_size[t].items())} for t in TRUTHS},
            "clips_found_in_any_frame": {
                t: [sum(v for (tt, _), v in clip_found.items() if tt == t),
                    sum(1 for (tt, _) in clip_found if tt == t)] for t in TRUTHS
            },
            "frames_with_boxes_elsewhere_unchecked": dict(other_boxes),
        }
    low, high = CUTS["lower 0.2"], CUTS["default 0.5"]
    res["added_by_lower_cut"] = dict(Counter(
        r["truth"] for r in rows if called(r, high) == "missed" and called(r, low) != "missed"))
    res["frames_by_size"] = dict(Counter((r["truth"], size_bucket(r["box"])) for r in rows).most_common())
    res["frames_by_size"] = {f"{t} {s}": n for (t, s), n in res["frames_by_size"].items()}
    Path("out/scores.json").write_text(json.dumps(res, indent=1))
    for cut_name, c in res["cuts"].items():
        print(f"\n== {cut_name}")
        for t in TRUTHS:
            n = sum(c["called"][t].values())
            print(f"{t:10s} n={n}  {c['called'][t]}  clips {c['clips_found_in_any_frame'][t]}  "
                  f"boxes elsewhere (unchecked) {c['frames_with_boxes_elsewhere_unchecked'].get(t, 0)}")
        print("found/frames by size:", json.dumps(c["found_by_size"]))
    print("\nframes the lower cut adds (missed at 0.5, found at 0.2):", res["added_by_lower_cut"])


if __name__ == "__main__":
    main()
