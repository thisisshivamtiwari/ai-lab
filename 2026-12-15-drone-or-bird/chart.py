"""Two panels from out/scores.json: what the detector called each target (0.5 cut), and drones found by size."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

s = json.loads(Path("out/scores.json").read_text())
c = s["cuts"]["default 0.5"]
truths = ["drone", "bird", "airplane", "helicopter"]
names = {"drone": "Drone", "bird": "Bird", "airplane": "Aeroplane", "helicopter": "Helicopter"}
parts = [("airplane", "called 'airplane'", "#2a78d6"), ("bird", "called 'bird'", "#7aa66a"),
         ("other", "something else", "#b5b4ad"), ("kite", "called 'kite'", "#b5b4ad"),
         ("missed", "missed", "#c2410c")]
plt.rcParams.update({"font.size": 11, "axes.edgecolor": "#b5b4ad"})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.6), dpi=160, gridspec_kw={"width_ratios": [1.35, 1]})
fig.patch.set_facecolor("#fcfcfb")

for ax in (a1, a2):
    ax.set_facecolor("#fcfcfb")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

seen = set()
for y, t in enumerate(reversed(truths)):
    n = sum(c["called"][t].values())
    left = 0
    for key, label, color in parts:
        v = c["called"][t].get(key, 0)
        if not v:
            continue
        a1.barh(y, v / n * 100, left=left, color=color, height=0.62,
                label=None if label in seen else label, zorder=2)
        seen.add(label)
        if v / n > 0.07:
            a1.text(left + v / n * 50, y, str(v), ha="center", va="center", color="white", fontsize=10)
        left += v / n * 100
    a1.text(101, y, f"of {n}", va="center", color="#52514e", fontsize=9.5)
a1.set_yticks(range(4))
a1.set_yticklabels([names[t] for t in reversed(truths)], color="#0b0b0b")
a1.set_xlim(0, 112)
a1.set_xticks([0, 50, 100])
a1.set_xticklabels(["0%", "50%", "100%"], color="#52514e")
a1.set_title("What it called the thing in the sky\n(frames, default 0.5 confidence cut)", fontsize=11.5, color="#0b0b0b")
a1.legend(loc="upper center", bbox_to_anchor=(0.47, -0.1), ncol=4, frameon=False, fontsize=9.5)

sizes = ["16-31 px", "32-63 px"]
for i, (cut, color) in enumerate([("default 0.5", "#2a78d6"), ("lower 0.2", "#9cc3ec")]):
    fb = s["cuts"][cut]["found_by_size"]["drone"]
    vals = [fb[k][0] / fb[k][1] * 100 for k in sizes]
    xs = [x + (i - 0.5) * 0.36 for x in range(len(sizes))]
    a2.bar(xs, vals, width=0.34, color=color, label=f"cut {cut.split()[1]}", zorder=2)
    for x, k, v in zip(xs, sizes, vals):
        a2.text(x, v + 2, f"{fb[k][0]}/{fb[k][1]}", ha="center", fontsize=9.5, color="#0b0b0b")
a2.set_xticks(range(len(sizes)))
a2.set_xticklabels(["16-31 px wide", "32-63 px wide"], color="#0b0b0b")
a2.set_ylim(0, 112)
a2.set_yticks([0, 50, 100])
a2.set_yticklabels(["0%", "50%", "100%"], color="#52514e")
a2.grid(axis="y", color="#ecebe6", lw=1)
a2.set_axisbelow(True)
a2.set_title("Drone frames found, by drone size in a\n640x512 frame (most birds here were 16-31 px)", fontsize=11.5, color="#0b0b0b")
a2.legend(frameon=False, fontsize=9.5, loc="upper left")

fig.suptitle(f"RF-DETR Nano (COCO, no drone class) on {s['frames']} labelled frames from {s['clips']} public clips "
             "(our small test, one run, not a benchmark)", fontsize=10.5, color="#52514e", y=0.995)
fig.tight_layout()
Path("media").mkdir(exist_ok=True)
fig.savefig("media/drone-or-bird.png", facecolor=fig.get_facecolor())
print("media/drone-or-bird.png")
