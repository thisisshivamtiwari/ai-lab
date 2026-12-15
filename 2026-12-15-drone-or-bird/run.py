"""Run RF-DETR Nano (COCO weights, no training) on 10 labelled frames from each downloaded clip.

Every detection down to a score of 0.05 is kept, so score.py can compare the default 0.5 cut with a lower one.
"""
import json
import time
from pathlib import Path

import cv2
from mcos_decoder import load_groundtruth
from rfdetr import RFDETRNano
from rfdetr.assets.coco_classes import COCO_CLASSES

FRAMES_PER_CLIP = 10
KEEP_FROM = 0.05
DATA = Path("data")
OUT = Path("out")


def labelled_frames(clip):
    boxes = load_groundtruth(str(DATA / clip.replace(".mp4", "_LABELS.mat")))
    cap = cv2.VideoCapture(str(DATA / clip))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    have = [i for i in range(min(n, len(boxes))) if boxes[i] is not None]
    picks = [have[int(k * len(have) / FRAMES_PER_CLIP)] for k in range(FRAMES_PER_CLIP)] if have else []
    for i in picks:
        cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, bgr = cap.read()
        if ok:
            yield i, cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), boxes[i]
    cap.release()


def main():
    OUT.mkdir(exist_ok=True)
    model = RFDETRNano()
    clips = json.loads((DATA / "clips.json").read_text())
    rows, t0 = [], time.time()
    for clip in clips:
        truth = clip.split("_")[1].lower()
        for frame, rgb, (x, y, w, h) in labelled_frames(clip):
            det = model.predict(rgb, threshold=KEEP_FROM, include_source_image=False)
            rows.append({
                "clip": clip, "truth": truth, "frame": frame,
                "box": [round(v, 1) for v in (x, y, x + w, y + h)],
                "dets": [
                    {"label": COCO_CLASSES.get(int(c), f"id{int(c)}"),
                     "score": round(float(s), 3), "box": [round(float(v), 1) for v in b]}
                    for b, s, c in zip(det.xyxy, det.confidence, det.class_id)
                ],
            })
        print(f"{clip}: {len(rows)} frames, {time.time() - t0:.0f}s", flush=True)
    (OUT / "detections.json").write_text(json.dumps(rows))
    print(f"{len(rows)} frames in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
