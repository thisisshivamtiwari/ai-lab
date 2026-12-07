# Post kit: chronos3-text-steering (7 Dec 2026)

**The one finding:** Amazon's new Chronos-3 lets you steer a forecast with a sentence. On 9 made-up daily lead series,
"ads paused 10-14 Dec, they bring about two thirds of enquiries" cut the error on the paused days from 24.8 to 4.6 a
day and the forecast band held the truth 100% of the time (0% without the sentence). But "a promotion, well above
normal" only got a third of the real lift, with a band as narrow as before: the model never says "I don't know the size".

**Everyday analogy for the translation step:** the forecasting model doesn't read English. An LLM first rewrites your
note into the few sentence shapes it was trained on, like a receptionist turning "I'm away next week" into a calendar
block with dates and a length. If your note has no size, the receptionist invents one.

**3 facts with sources**
1. Chronos-3: 25M to 1.5B parameters, Apache 2.0, text steering via an LLM translator and a Qwen3-Embedding-0.6B
   encoder; Amazon reports text cuts error about 30% on its fev-text benchmark.
   Source: https://www.amazon.science/blog/introducing-chronos-3-steering-forecasts-with-natural-language (4 Dec 2026)
2. The package ships only an Amazon Bedrock translator; the `Translator` base class is one abstract method, so any LLM
   works (we used Claude Code). Source: https://github.com/amazon-science/chronos-forecasting (chronos-forecasting 3.0.0)
3. Our test: chronos-3-small on an M2 CPU, 9 synthetic series (gym, clinic, hotel x 3 seeds), 14-day horizon.
   Pause: error 24.8 -> 4.6, band 0% -> 100%. Promotion with no size in the text: 29.7 -> 22.0, band 4% -> 19%.
   Irrelevant note: forecasts moved 0.6 a day on average. Source: this folder's README and results/summary.json.

**Visual:** media/steering.png (one gym series, three panels: pause, promotion, irrelevant note; blue no text, red
with text, dashed truth, yellow the event days).

**Repo:** https://github.com/thisisshivamtiwari/ai-lab/tree/main/2026-12-07-chronos3-text-steering

**Honest limit:** 9 synthetic series, one model size, one translator model, one run. Not a benchmark. The promo
result is about vague text, not about the model being bad: give it the number and it lands.

**Why it matters for marketing reports:** a weekly report that forecasts next week's leads should take the plan
(pauses, promos, budget changes) as input, and the plan must carry sizes. When it doesn't, the report should say the
forecast is unsized, because the model won't.
