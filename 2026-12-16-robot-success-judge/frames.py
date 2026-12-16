"""Extract the first and last frame of every sampled clip (start/end only, so clip length can't leak the label)."""
import csv
import pathlib
import subprocess

out = pathlib.Path("data/frames")
out.mkdir(parents=True, exist_ok=True)
for row in csv.DictReader(open("episodes.csv")):
    stem = pathlib.Path(row["clip"]).stem
    start, end = out / f"{stem}_start.png", out / f"{stem}_end.png"
    if not start.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", row["clip"], "-frames:v", "1", start], check=True)
    if not end.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.5", "-i", row["clip"], "-update", "1", end], check=True)
print(len(list(out.glob("*.png"))), "frames")
