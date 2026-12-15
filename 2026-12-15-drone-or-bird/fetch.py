"""Download 25 visible-light clips per class (+ their label files) from the CC0 Drone-detection-dataset.

Clips are picked evenly across each class's list, so different days, distances and backgrounds are mixed.
"""
import json
import sys
import urllib.request
from pathlib import Path

REPO = "DroneDetectionThesis/Drone-detection-dataset"
COMMIT = "master"
RAW = f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/Data/Video_V/"
API = f"https://api.github.com/repos/{REPO}/contents/Data/Video_V"
CLASSES = ["DRONE", "BIRD", "AIRPLANE", "HELICOPTER"]
PER_CLASS = int(sys.argv[1]) if len(sys.argv) > 1 else 25
OUT = Path("data")


def main():
    OUT.mkdir(exist_ok=True)
    names = [e["name"] for e in json.load(urllib.request.urlopen(API))]
    picked = []
    for cls in CLASSES:
        clips = sorted(n for n in names if n.startswith(f"V_{cls}_") and n.endswith(".mp4"))
        step = len(clips) / PER_CLASS
        picked += [clips[int(i * step)] for i in range(PER_CLASS)]
    for clip in picked:
        for name in (clip, clip.replace(".mp4", "_LABELS.mat")):
            dest = OUT / name
            if not dest.exists():
                urllib.request.urlretrieve(RAW + name, dest)
    (OUT / "clips.json").write_text(json.dumps(picked, indent=1))
    print(f"{len(picked)} clips in {OUT}/")


if __name__ == "__main__":
    main()
