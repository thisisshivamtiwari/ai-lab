"""Three panels from out/summary.json: figures read right, figures in the asked format, revenue made up."""
import json
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

s = json.loads(Path("out/summary.json").read_text())["summary"]
models = ["VisionPsy2-490M", "VisionPsy2-850M"]
labels = ["490M (pruned)", "850M"]
panels = [
    ("Figures read right\n(any format)", "right", "fields"),
    ("Figures in the format\nwe asked for", "strict_format", "fields"),
    ("Revenue made up when\nthe report had none", "rev_absent_invented", "rev_absent"),
]
plt.rcParams.update({"font.size": 11, "axes.edgecolor": "#b5b4ad"})
fig, axes = plt.subplots(1, 3, figsize=(11, 4.2), dpi=160)
fig.patch.set_facecolor("#fcfcfb")
for ax, (title, num, den) in zip(axes, panels):
    ax.set_facecolor("#fcfcfb")
    vals = [s[m][num] / s[m][den] * 100 for m in models]
    color = "#c2410c" if num == "rev_absent_invented" else "#2a78d6"
    ax.bar(range(2), vals, width=0.6, color=color, zorder=2)
    for x, m in enumerate(models):
        ax.text(x, vals[x] + 3, f"{s[m][num]}/{s[m][den]}", ha="center", color="#0b0b0b", fontsize=10.5)
    ax.set_xticks(range(2))
    ax.set_xticklabels(labels, color="#0b0b0b")
    ax.set_ylim(0, 115)
    ax.set_yticks([0, 50, 100])
    ax.set_yticklabels(["0%", "50%", "100%"], color="#52514e")
    ax.set_title(title, fontsize=11.5, color="#0b0b0b")
    ax.grid(axis="y", color="#ecebe6", lw=1)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
fig.suptitle("VisionPsy2 reading 24 made-up weekly ad-report screenshots (our small test, one run, greedy decoding)",
             fontsize=11, color="#52514e", y=0.99)
fig.tight_layout()
Path("media").mkdir(exist_ok=True)
fig.savefig("media/ad-report-numbers.png", facecolor=fig.get_facecolor())
print("media/ad-report-numbers.png")
