# Post kit: drone-or-bird (2026-12-15)

**The one finding:** an ordinary, off-the-shelf object detector has no word for "drone". It called a small drone an
"airplane" in 156 of 250 frames and missed 93. It gave real aeroplanes and helicopters that same "airplane" label.
Lowering its confidence bar found 223 of 250 drone frames, but only 66 of the 316 extra frames it flagged were
drones.

**Everyday analogy:** it's like a child who knows "plane" and "bird" but has never heard the word "drone". Point at
one and they'll say "plane". Ask them to shout at anything they're not sure about, and they'll shout at a lot more
than drones.

**3 facts, with sources:**
1. RF-DETR v1.13.2 came out on 12 Dec 2026 (Core ML export, verified downloads). The Nano model is Apache 2.0 and
   trained on COCO, whose 80 everyday classes include airplane, bird and kite but no drone.
   Sources: https://github.com/roboflow/rf-detr/releases/tag/1.13.2 and https://pypi.org/project/rfdetr/1.13.2/
2. The test clips are public (CC0): a Swedish drone-detection dataset of 285 visible-light videos of drones, birds,
   aeroplanes and helicopters, one labelled target per frame.
   Source: https://github.com/DroneDetectionThesis/Drone-detection-dataset (Svanström et al., Data in Brief 2021)
3. Our numbers (970 frames from 97 clips, one run, M2 CPU):
   - at the default 0.5 cut, drones 32-63 px wide were found in 90/101 frames, but drones 16-31 px wide in only
     62/138;
   - birds at 16-31 px wide were found in 10/185 frames;
   - at a 0.2 cut, drones were found in 223/250 frames;
   - bird frames called "airplane" rose from 7/230 to 44/230.
   Source: this folder's out/scores.json

**Visual:** media/drone-or-bird.png. Left: what it called each object. Right: drones found by size, at 0.5 vs 0.2.

**Repo:** https://github.com/thisisshivamtiwari/ai-lab/tree/main/2026-12-15-drone-or-bird

**The honest limit:**
- Our small test, not a benchmark: one model, one run, daylight clips from one dataset, and 10 frames per clip that
  aren't independent.
- A detector trained with a drone class would do differently.
- We didn't judge boxes elsewhere in the frame, so no false-alarm rate is claimed.

**Framing:** civil safety only (airfields, inspection sites). Never anything about countering or targeting drones. It
was a test of someone else's model on public data, never something Shivam built or flew.
