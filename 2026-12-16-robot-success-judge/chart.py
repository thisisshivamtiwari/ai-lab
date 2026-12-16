"""Chart from results/scores.json: how often each judge said "success" on real failures and on real successes
(full picture vs crop), plus one failed attempt the small model called a success."""
import csv
import json
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

s = json.loads(pathlib.Path("results/scores.json").read_text())
example_id = sys.argv[1] if len(sys.argv) > 1 else None
setups = [("full", "Full picture"), ("crop", "Crop of the task area")]
bars = [("Qwen3.5-2B-8bit", "failures", "#c2410c", "Qwen3.5-2B (local), on failures"),
        ("Qwen3.5-2B-8bit", "successes", "#f0a27a", "Qwen3.5-2B (local), on successes"),
        ("claude-haiku-5-5", "failures", "#1f5fa8", "Claude Haiku 5.5, on failures"),
        ("claude-haiku-5-5", "successes", "#9cc3ec", "Claude Haiku 5.5, on successes")]

plt.rcParams.update({"font.size": 11, "axes.edgecolor": "#b5b4ad"})
fig = plt.figure(figsize=(12, 5.2), dpi=160)
fig.patch.set_facecolor("#fcfcfb")
grid = fig.add_gridspec(2, 2, width_ratios=[1.45, 1])
ax = fig.add_subplot(grid[:, 0])
ax.set_facecolor("#fcfcfb")
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
width = 0.2
for i, (model, series, color, label) in enumerate(bars):
    key = f"said_success_on_{series}"
    xs = [x + (i - 1.5) * (width + 0.01) for x in range(len(setups))]
    runs = [s[f"{model}_{v}"] for v, _ in setups]
    vals = [r[key] / r[series] * 100 for r in runs]
    ax.bar(xs, vals, width=width, color=color, label=label, zorder=2)
    for x, r, v in zip(xs, runs, vals):
        ax.text(x, v + 2, f"{r[key]}/{r[series]}", ha="center", fontsize=8.5, color="#0b0b0b")
ax.set_xticks(range(len(setups)))
ax.set_xticklabels([name for _, name in setups], color="#0b0b0b")
ax.set_ylim(0, 112)
ax.set_yticks([0, 50, 100])
ax.set_yticklabels(["0%", "50%", "100%"], color="#52514e")
ax.grid(axis="y", color="#ecebe6", lw=1)
ax.set_axisbelow(True)
ax.set_title('How often the judge answered "success"\n(right answer: 0% on failures, 100% on successes)',
             fontsize=11.5, color="#0b0b0b")
ax.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=2)

if example_id:
    row = next(r for r in csv.DictReader(open("episodes.csv")) if r["id"] == example_id)
    stem = pathlib.Path(row["clip"]).stem
    titles = {"start": f'Told: "{row["task"]}"\nStart',
              "end": 'End: failed. Qwen said "success" in all 4 setups,\nHaiku said "failure" in all 4'}
    for j, which in enumerate(("start", "end")):
        a = fig.add_subplot(grid[j, 1])
        a.imshow(Image.open(f"data/frames/{stem}_{which}.png"))
        a.set_xticks([])
        a.set_yticks([])
        a.set_title(titles[which], fontsize=9.5, color="#0b0b0b")

fig.suptitle("98 public robot-arm attempts (ArmnetBench, SO-101, 7 tasks, 49 failed and 49 succeeded), judged from the "
             "start and end frame only.\nOur small test, one run each, not a benchmark",
             fontsize=9.5, color="#52514e", y=0.999)
fig.tight_layout()
fig.savefig("media/robot-success-judge.png", facecolor=fig.get_facecolor())
print("media/robot-success-judge.png")
