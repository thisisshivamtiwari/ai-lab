# drone-or-bird

> **Correction, 18 December 2026.** This page said "Size decides it". Size matters, but so does what the object
> is. At the default 0.5 cut, among targets 16-31 px wide the model found 62 of 138 drones (45%), 33 of 109
> aeroplanes (30%), 9 of 68 helicopters (13%) and 10 of 185 birds (5%). Among targets 32-63 px wide it found 90 of
> 101 drones (89%), 35 of 47 helicopters (74%), 65 of 106 aeroplanes (61%) and 16 of 45 birds (36%). Bigger is not
> always better either: helicopters 64 px and wider were found in 69 of 125 frames (55%), fewer than at 32-63 px.
> So at the same size, the kind of object changes the find rate a lot. Counted from `out/scores.json`
> (`found_by_size`) and checked against `out/detections.json` with `score.py`'s rules; no code or results were
> changed.

**What launched:** Roboflow [RF-DETR v1.13.2](https://github.com/roboflow/rf-detr/releases/tag/1.13.2) (12 Dec 2026:
Core ML export, keypoint checkpoints, verified downloads; also on [PyPI](https://pypi.org/project/rfdetr/1.13.2/)).
RF-DETR Nano is Apache 2.0. (The Atto, Femto and Pico sizes have a different licence and are not used here.)

**The question:** point an ordinary, off-the-shelf object detector at the sky. What does it call a small drone, and
what does it call a bird? How does that change with the size of the thing in the picture? And does accepting less
sure answers help? This is the kind of check you'd run before trusting a general detector for airfield or
inspection-site awareness. It is inference only: no training, no fine-tuning.

## Setup (our small test)

- **Data:** the [Drone-detection-dataset](https://github.com/DroneDetectionThesis/Drone-detection-dataset) by
  Svanström, Englund and Alonso-Fernandez (CC0-1.0). We used visible-light video only, 640x512 at 30 fps, with one
  labelled target per frame.
  - We took 25 clips per class (drone, bird, aeroplane, helicopter), picked evenly across each class's list.
  - 3 clips gave no readable labelled frames (2 bird, 1 helicopter), leaving **97 clips**.
  - We took 10 evenly spaced labelled frames from each clip: **970 frames** (drone 250, bird 230, aeroplane 250,
    helicopter 240).
  - Labels were read with [mcos-decoder](https://pypi.org/project/mcos-decoder/) 0.1.0 (MIT), so no MATLAB is needed.
- **Model:** `rfdetr==1.13.2`, `RFDETRNano()` with its pretrained COCO weights, default input size, Apple M2 CPU, one
  run. COCO has `airplane`, `bird` and `kite` but **no drone class**, so "what does it call a drone?" is the honest
  version of the question.
- **Scoring (`score.py`):**
  - A detection is on the target when its centre is inside the labelled box, or the box's centre is inside the
    detection. The labels are loose around small objects.
  - The frame's answer is the highest-scoring on-target detection above the cut; with no such detection, the
    target was missed.
  - Cuts tested: 0.5 (the `predict()` default) and 0.2 (a "less sure" answer).
  - Size is the square root of the labelled box area, in pixels.

## Results (970 frames, 97 clips, one run)

![chart](media/drone-or-bird.png)

**At the default 0.5 cut:**

| True object | called "airplane" | called "bird" | other | missed |
|---|---|---|---|---|
| Drone (250 frames) | 156 | 1 | 0 | 93 |
| Bird (230) | 7 | 19 | 0 | 204 |
| Aeroplane (250) | 133 | 0 | 0 | 117 |
| Helicopter (240) | 103 | 7 | 3 | 127 |

- **A drone is an "airplane" to this model:** 156 of 250 drone frames. It called one drone frame a bird.
- **"Airplane" is not a drone signal.** The same label landed on 133 of 250 real aeroplane frames, 103 of 240
  helicopter frames and 7 of 230 bird frames. A rule like "airplane means drone" would be right about 156 of the 399
  "airplane" frames, which says more about how we picked the clips than about any real sky.
- **Size decides it:**
  - Drones 32-63 px wide were found in 90 of 101 frames.
  - Drones 16-31 px wide were found in 62 of 138.
  - Under 16 px: 0 of 6 (too few to read anything into).
  - Most birds here were 16-31 px wide (185 of 230 bird frames). At that size the model found 10 of 185 birds against
    62 of 138 drones. A small drone looks more like a small aircraft to it than a bird does.
- **Per clip:** at least one of the 10 frames was found in 21 of 25 drone clips, but in only 8 of 23 bird clips.

**Lowering the cut to 0.2 ("less sure" answers):**

- Drone frames found: 157 to **223 of 250**.
  - 16-31 px: 62 to 115 of 138.
  - 32-63 px: 90 to 101 of 101.
  - Drone clips with at least one find: 21 to 25 of 25.
- The cost: the lower cut turned 316 missed frames into finds, and **only 66 of them were drones** (the other 250:
  112 bird, 78 helicopter, 60 aeroplane frames). Bird frames called "airplane" went from 7 to 44 of 230, and drone
  frames called "bird" from 1 to 14.
- So a less sure answer finds more drones, but on its own it doesn't tell a drone from the rest of the sky. It works
  as "look again" (a second check: a tracker, a closer camera, a person), not as an alarm.

## What didn't work or isn't covered

- **No drone class.** A model trained with a drone class would behave differently. This tests an off-the-shelf COCO
  detector only.
- **Boxes elsewhere in the frame are not judged.** `scores.json` counts them, but we checked only two by eye:
  - in a bird clip, the "car" boxes were real parked cars;
  - in a drone clip, the 0.2 "cow"/"horse" boxes were distant buildings in a field.
  
  Only one target per frame is labelled, so other birds in a flock count as "elsewhere". No false-alarm rate is
  claimed.
- **The sample:**
  - 10 frames per clip are not independent (same scene, same target).
  - The clips were filmed by one team in one region, mostly in daylight and clear sky.
  - The class mix is ours (25 clips each), so the "airplane"-label shares above say nothing about how often each
    object turns up in a real sky.
- **Not covered:** infrared video, the audio part of the dataset, and the RF-DETR Core ML export (the launch's
  headline feature). The Mac runs it on CPU and we did not time it.

## Reproduce

```sh
./run.sh   # fetch.py 25 -> run.py -> score.py -> chart.py (~1 min of inference on an M2 CPU after the downloads)
```

The clips (~49 MB) go to `data/` (not committed). The RF-DETR Nano weights (349 MB) go to `~/.cache/roboflow/models/`.

Data citation: Svanström F, Alonso-Fernandez F and Englund C (2021), "A Dataset for Multi-Sensor Drone Detection",
*Data in Brief*.
