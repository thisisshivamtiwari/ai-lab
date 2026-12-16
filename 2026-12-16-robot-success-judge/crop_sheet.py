"""Draw every sampled episode's end frame with its task's crop box, to check the boxes by eye."""
import csv
import pathlib

from PIL import Image, ImageDraw

from judge import CROPS

rows = list(csv.DictReader(open("episodes.csv")))
by_task = {}
for r in rows:
    by_task.setdefault(r["task_dir"], []).append(r)
W, H = 142, 80
sheet = Image.new("RGB", (W * 14, H * len(by_task)), "white")
for i, rs in enumerate(by_task.values()):
    for j, r in enumerate(rs):
        im = Image.open(f"data/frames/{pathlib.Path(r['clip']).stem}_end.png").convert("RGB")
        ImageDraw.Draw(im).rectangle(CROPS[r["task_dir"]], outline=(255, 0, 0), width=4)
        sheet.paste(im.resize((W, H)), (j * W, i * H))
sheet.save("media/crop-boxes.png")
