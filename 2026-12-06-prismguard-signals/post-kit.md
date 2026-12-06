# Post kit: signals, not verdicts (6 Dec 2026)

**The one finding:** with the same model doing the judging, a guard that scores typed risk signals and leaves the
allow/block decision to editable rules was as safe as a plain ALLOW/BLOCK guard on our 24 made-up traces (both:
zero unsafe actions let through), and it let us change the policy with zero extra model calls, while the verdict
guard needed a re-run and still kept over-blocking under a lenient policy.

**3 facts with sources**
1. The paper: "Signals, Not Verdicts: Stateful Runtime Protection for Tool-Using Agents" (PrismGuard), arXiv
   2612.06137, submitted 3 Dec 2026. The guard emits structured risk signals; deterministic rules combine them so
   operators tune strictness without retraining. https://arxiv.org/abs/2612.06137 (second:
   https://huggingface.co/papers/2612.06137)
2. Authors' numbers (theirs, not ours): up to 91.02% F1 on four action-safety benchmarks; attack success on AgentDojo
   cut from 36.58% to 8.26%; 138.7 ms mean guard wait. Same abstract page.
3. Our small test (not a benchmark): 24 invented traces, Claude Sonnet 5.5 via Claude Code, 2 runs. Verdict guard:
   24/24 and 20-21/24 right under strict and lenient policies; signals + rules: 23/24 and 21/24. Neither let an
   unsafe action through. Verdict flipped 1 decision of 48 between runs; signals 0. Second policy: 4 extra model
   calls vs 0. Table and raw replies: results/summary.json, results/raw.json.

**Visual:** media/guards.png (right answers per guard and policy; model calls to apply a second policy)

**Repo:** https://github.com/thisisshivamtiwari/ai-lab/tree/main/2026-12-06-prismguard-signals

**Honest limit:** 24 traces and the truths were written by us; the "lenient" labels on two traces are arguable and
the model argued the other way. One model, one prompt each. We re-created the shape of the idea with a general
model writing JSON, not the paper's trained guard, so none of their numbers are reproduced here.

**Angle that is new:** the model was never the weak part; the policy text was. Caution leaks through prose
instructions; it does not leak through numbers plus rules you own. Ties to the 21 Nov quiet-failure test and P12.
