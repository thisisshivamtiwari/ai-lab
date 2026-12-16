# Post kit: robot-success-judge (2026-12-16)

**The one finding:** we showed a small vision model, running on a laptop, the before and after photo of 98 real
robot-arm attempts. It said "success" every time, all 49 failures included, and swapping the answer words or
cropping to the task area didn't change that. Claude Haiku 5.5 erred the other way. It almost never called a failure
a success (2 of 49), but it recognised only 25 of 49 real successes.

**Everyday analogy:** two people checking a cleaner's work from a before and an after photo. One ticks "done" on
every room without looking. The other only ticks a room when it's obviously spotless, and sends half the clean rooms
back to be checked again. Neither is the checker you'd want. But the second one never lets a dirty room through.

**3 facts, with sources:**
1. FailBench (Metric AI Lab, arXiv 2609.03611, 3 Sep 2026) tested AI models as robot-success judges on 2,197
   attempts from 14 sources:
   - the best reached 0.77 balanced accuracy;
   - general models lean towards "success" when the evidence is unclear;
   - cropping to the relevant area added about 2 points.

   Its data is not released yet.
   Sources: https://arxiv.org/abs/2609.03611 and https://metric-ai-lab.github.io/failbench
2. ArmnetBench v0.1 (arXiv 2611.03168, one of FailBench's sources) is public under Apache 2.0. It holds real
   attempts by a low-cost SO-101 arm, run by 7 robot policies (pi0, pi0.5, GR00T N1.7, SmolVLA, ACT, Diffusion,
   MolmoAct2), each labelled success or failure.
   Sources: https://arxiv.org/abs/2611.03168 and https://huggingface.co/datasets/armnet/armnetbench_v01_robometer
3. Our numbers (98 attempts across 7 tasks, 49 failed and 49 succeeded; start and end frame only; one run each):
   - Qwen3.5-2B (8-bit, on an M2 Mac, about 2 s an attempt) said "success" on 49/49 failures and 49/49 successes;
     with the answer words swapped, 48/49 failures.
   - Claude Haiku 5.5 said "success" on 2/49 failures and 25/49 successes; with the crop, 0/49 and 24/49.
   - Its misses clustered by task: it recognised 0/7 tool-insert successes, where the gripper still covers the
     tool at the end.

   Source: this folder's results/scores.json

**Visual:** media/robot-success-judge.png. On the left, how often each judge said "success" on failures and on
successes, full picture vs crop. On the right, one failed attempt (the ring knocked off the board) that the small
model called a success in all 4 setups.

**Repo:** https://github.com/thisisshivamtiwari/ai-lab/tree/main/2026-12-16-robot-success-judge

**The honest limit:**
- Our small test, not a benchmark: 98 attempts, two 240p frames each, one prompt wording, one run.
- Not comparable with FailBench's 0.77: a different set of attempts, and FailBench shows video.
- One small general model. A robot-trained judge, or one that watches the video, may do much better.
- "The gripper hides the finished job" is our guess for Haiku's misses, not something we tested.

**Framing:** a test of other people's models on public robot data. Shivam didn't build or run the robot.
