# robot-success-judge

> **Correction, 17 December 2026.** The Claude calls on this page went through a Claude Code account that adds its own
> standing instructions to every request, on top of the prompt shown here. They ask for caution and for checking
> things. This page did not say so before. It affects only the Claude Haiku rows: its habit of answering "failure" may
> be partly that caution and not the model. The Qwen results were run locally and are not affected. Nothing has been
> re-run.

**What it builds on:**
- [FailBench](https://metric-ai-lab.github.io/failbench) ([arXiv 2609.03611](https://arxiv.org/abs/2609.03611),
  3 Sep 2026). It asks AI models to judge whether a robot attempt succeeded: 2,197 attempts from 14 sources. The
  paper reports:
  - the best judge reaches 0.77 balanced accuracy (Gemini 3 Flash, macro);
  - general models lean towards "success" when the evidence is unclear;
  - cropping to the relevant area adds about 2 points.

  Its data is marked "soon" and is not downloadable yet.
- [ArmnetBench v0.1](https://huggingface.co/collections/armnet/armnetbench-v01), from "Rollout then Recycle"
  ([arXiv 2611.03168](https://arxiv.org/abs/2611.03168), v2 19 Nov 2026). It is one of FailBench's 14 sources:
  - real SO-101 arm rollouts from 7 robot policies (ACT, Diffusion, GR00T N1.7, MolmoAct2, pi0, pi0.5, SmolVLA),
    labelled success, failure or suboptimal;
  - Apache 2.0 on Hugging Face, not gated.

**The question:** a robot fleet needs something to check its own work. Can a small vision model running on a laptop
tell, from a photo before and a photo after, whether the arm did what it was told? How often does it say "done"
when the robot failed? And does showing only the area that matters help?

## Setup (our small test)

- **Data** (`select_episodes.py`): the 240p `armnet/armnetbench_v01_robometer` copy, `so101` config, front camera.
  - Robot-policy attempts only. Teleoperated demos are left out, and so are "suboptimal" ones.
  - 7 tasks x 7 failures + 7 successes, seed 16: **98 attempts**, 49 failed and 49 succeeded.
  - The 8th task, cable_clip, has no robot-policy successes in the data, so it drops out.
  - Tasks: stack blocks, unplug a cable, eye drops to basket, eye drops to shelf, ring onto peg, tool into slot,
    tool out of box.
- **Input** (`frames.py`): only the first and the last frame, 426x240, each scaled to 640 px on its long side.
  - ArmnetBench's authors warn that clip length gives the label away (failures run until the operator stops them),
    so no video and no length is shown.
  - The prompt is: *A robot arm was told: "{task}". The first image is the scene at the start of the attempt, the
    second is the scene at the end. Did the robot complete the task? Answer with exactly one word: success or
    failure.*
- **Four setups per model** (2 x 2):
  - full picture, or a **crop of the task area**;
  - the answer words as "success or failure", or **swapped** to "failure or success". A model that reads the
    pictures should not care about the word order.
  - The crops are one hand-drawn box per task, drawn before any model ran (`CROPS` in `judge.py`). The camera moves
    a little between recording sessions, so each box is wide enough to hold the target in all 14 of its task's
    attempts. We checked them by eye: [media/crop-boxes.png](media/crop-boxes.png).
- **Models:**
  - **Small local:** `mlx-community/Qwen3.5-2B-8bit` (2.7 GB) with `mlx-vlm==0.8.5` on an Apple M2 GPU.
    Temperature 0, thinking off. Median 1.7-2.1 s an attempt.
  - **Reference:** Claude Haiku 5.5 through Claude Code (`claude -p`, no tools, same images and prompt). All 392
    replies confirmed `claude-haiku-5-5`. Median 1.9-4.0 s.
- One run per setup. Balanced accuracy is the average of "failures caught" and "successes recognised", so a judge
  that always says the same word scores 0.50.

## Results (98 attempts, one run per setup)

![chart](media/robot-success-judge.png)

| Judge, setup | said "success" on the 49 failures | said "success" on the 49 successes | balanced accuracy |
|---|---|---|---|
| Qwen3.5-2B, full picture | 49 | 49 | 0.50 |
| Qwen3.5-2B, crop | 49 | 49 | 0.50 |
| Qwen3.5-2B, full, words swapped | 48 | 49 | 0.51 |
| Qwen3.5-2B, crop, words swapped | 48 | 47 | 0.49 |
| Claude Haiku 5.5, full picture | 2 | 25 | 0.73 |
| Claude Haiku 5.5, crop | 0 | 24 | 0.74 |
| Claude Haiku 5.5, full, words swapped | 3 | 21 | 0.68 |
| Claude Haiku 5.5, crop, words swapped | 1 | 22 | 0.71 |

- **The small model is no judge here.** Qwen3.5-2B answered "success" 388 times out of 392, including every one of
  the 49 failures in the plain setups.
  - Swapping the answer words didn't change that (48/49), so it isn't simply picking the first word offered.
  - Cropping didn't change it either.
  - The 95% interval on "said success when it failed" is 93-100% for the plain setups: this is not a near miss.
- **Claude Haiku 5.5 leans the other way.** It almost never called a failure a success: 0-3 of 49 across the four
  setups. But it recognised only 21-25 of 49 real successes.
  - The misses cluster by task:
    - tool into slot: 0/7 recognised (full and crop);
    - eye drops to basket: 1/7 full, 2/7 crop;
    - unplug cable: 2/7.
  - Block stacking (7/7) and eye drops to shelf (6-7/7) were easy.
  - **A guess, not tested:** a successful clip ends at the moment of success, so the gripper is often still on the
    object (the tool is in its slot but the hand hides it). The scene doesn't yet *look* finished.
- **The crop did little at this size.** Qwen didn't change. For Haiku, failures called success went from 2 to 0 and
  recognised successes from 25 to 24. FailBench measured about +2 points from cropping on 2,197 attempts. With 98,
  we can't see an effect that small either way.
- **The word order mattered to Haiku a little.** 15 of 98 answers changed between the plain and the swapped prompt on
  the full picture, and 7 of 98 on the crop. Both swapped runs scored lower (0.68 and 0.71).
- **For a fleet, the two kinds of wrong cost different things:**
  - The small model's "success" means nothing: a robot that fails would be logged as done.
  - Haiku's "success" was right in 25 of 27 cases on the full picture (24 of 24 on the crop). But its "failure"
    would send about half the good attempts to a person.

  Read this way, it is a "look again" filter, not a judge.

## What didn't work or isn't covered

- **Not FailBench.** Its data isn't released yet. ArmnetBench is one of its 14 sources, but we picked our own 98
  attempts, so our numbers can't be set against its 0.77. Different set, different models.
- **Only two frames, at 240p.** FailBench gives models the video, or 32 frames. A judge that sees the middle of the
  attempt (did the ring drop? was the tool pushed in?) may do much better. We used start/end frames on purpose,
  because clip length leaks the label.
- **One small model.** Qwen3.5-2B at 8-bit is a general chat model, not trained for this. A 4B model, or one
  fine-tuned on robot outcomes, may behave differently. This Mac's 8 GB limit kept us at 2B.
- **One prompt wording.** We tried no reasoning-first prompt and no examples in the prompt.
- **Parsing:** 2 of Haiku's 392 replies were a sentence, not one word. We took the first "success" or "failure" in
  the reply.
- **Small cells:** 7 attempts per task and class, so the per-task counts above are anecdotes, not rates.

## Reproduce

```sh
./run.sh   # select -> frames -> 4 setups x (Qwen3.5-2B via MLX, Haiku 5.5 via claude -p) -> score -> chart
```

- **Needs:** Apple silicon, `uv` and `ffmpeg`, plus a Claude Code login for the Haiku reference.
- **Downloads:** the metadata parquet (12 MB) and 98 clips (23 MB) go to `data/` (not committed). The Qwen weights
  (2.7 GB) go to the Hugging Face cache.
- **Outputs:** answers in `results/*.jsonl`, totals in `results/scores.json`, attempt list in `episodes.csv`.

Data: ArmnetBench v0.1 (Apache 2.0), "Rollout then Recycle", arXiv 2611.03168.
