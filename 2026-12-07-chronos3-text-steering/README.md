# Can you steer a forecast with a sentence? Chronos-3 on synthetic ad-campaign leads, with Claude Code as the translator

> **Correction, 18 December 2026.** The note under the results table said there were 45 affected day-forecasts per
> cell for both the pause and the promotion. That is right for the pause (5 days x 9 series) but not for the
> promotion: it covers 3 days x 9 series = 27 day-forecasts per cell. The promotion figures in the table (4% and 19%
> band held, i.e. 1 and 5 of 27) were already computed on 27, so no number in the table changes. Separately,
> `make_data.py` built its random seed with Python's `hash()`, which changes from one process to the next, so a
> re-run gave different series from the committed `data/` files. The seed now uses fixed per-business offsets
> (gym 6, clinic 0, hotel 94), recovered from the committed files; a re-run now reproduces them exactly. The
> committed data and results were not changed.

**What launched:** Amazon's Chronos-3, a family of time-series foundation models (25M to 1.5B parameters, Apache 2.0)
whose forecasts can be steered by plain text: an LLM first translates the text into the fixed vocabulary the model was
trained on ("a temporary negative level shift, occurring at 2 steps into the forecast window ..."), a Qwen3-Embedding
encoder embeds it, and the forecaster attends to it alongside the history.

- Official: [Amazon Science blog, 4 Dec 2026](https://www.amazon.science/blog/introducing-chronos-3-steering-forecasts-with-natural-language),
  [GitHub](https://github.com/amazon-science/chronos-forecasting) (README says released 6 Dec),
  [amazon/chronos-3-small](https://huggingface.co/amazon/chronos-3-small), PyPI `chronos-forecasting` 3.0.0 (4 Dec)
- Second source: [The Neuron, 7 Dec 2026](https://www.theneuron.ai/digest/everything-that-happened-in-ai-today-december-7-2026/)

## The question

A weekly marketing report has to forecast next week's leads, and the person writing it knows things the numbers
don't: the ads are paused for five days, a promotion runs at the weekend. Does telling the model that in one sentence
produce a better forecast? What happens when the sentence has no size in it ("well above normal")? And does an
irrelevant note ("the office is being repainted") leave the forecast alone?

The package only ships a translator for Amazon Bedrock (AWS credentials), which we don't have. `Translator` is an
abstract class with one method, so `common.py` implements it with Claude Code (`claude -p`, Claude Sonnet 5.5): the
tool's JSON schema goes into the prompt and the reply is parsed as JSON.
That `Translator._complete` contract is undocumented upstream; the docs PR from this experiment is
[amazon-science/chronos-forecasting#560](https://github.com/amazon-science/chronos-forecasting/pull/560).

## What we did

- 9 synthetic daily lead series (`make_data.py`): three invented businesses (a gym, a dental clinic, a hotel) x 3
  noise seeds, 120 days of history, weekly pattern, a mild trend. Everything is made up.
- 14-day forecast (8-21 Dec 2026) under four conditions: no text, and one sentence each for
  - **pause**: "Paid ads ... are paused from 2026-12-10 to 2026-12-14 ... the ads normally bring in about two thirds
    of the daily enquiries" (truth: those days x0.35);
  - **promo**: "a three-day promotion from 2026-12-12 to 2026-12-14 with roughly double the usual ad budget ... well
    above normal" (truth: x1.8; the text gives no size for the lift);
  - **irrelevant**: office repainted, new coffee machine, a party on the 18th (truth: unchanged).
- `amazon/chronos-3-small` (156M, 311 MB) on an Apple M2 CPU, 8 GB RAM; the text encoder
  (Qwen3-Embedding-0.6B, 1.2 GB) downloads on first use. 27 translator calls to Claude Sonnet 5.5 through Claude Code.
- Scored with the median's absolute error against the simulated truth on the affected days (whole window for the
  irrelevant note) and whether the truth fell inside the 10-90% band.

```
uv sync
uv run make_data.py       # data/
uv run run.py             # 27 claude -p calls (about 25 s per scenario with 3 workers), forecasts to results/
uv run evaluate.py        # tables, results/summary.json, media/steering.png
```

## Results (our small test: 9 synthetic series, one model size, one translator, one run)

Mean absolute error of the median on the affected days, and how often the 10-90% band held the truth:

| Scenario | No text: error | With text: error | No text: band held | With text: band held |
|---|---|---|---|---|
| Ads paused 10-14 Dec (text says "two thirds") | 24.8 | **4.6** | 0% | **100%** |
| Promotion 12-14 Dec (text says "well above normal") | 29.7 | 22.0 | 4% | 19% |
| Irrelevant note (whole window) | 3.9 | 4.0 | 85% | 87% |

(45 affected day-forecasts per cell for the pause and the promotion, 126 for the irrelevant note; errors in daily
enquiries, series means 19-57.)

- **A sentence with a size in it works.** All 9 pause translations became the same statement: a temporary negative
  level shift, steps 2-6, "a height about 64% of its recent level". The forecast dropped to within about 5 enquiries
  of the truth on the paused days and came back on the 15th, for all three businesses.
- **A vague sentence gives a vague lift.** The promotion text named the days but not the size, so the translator
  guessed: "a height about 0.25 to 0.40 of the context range" (it varied by seed). The forecast rose by roughly a
  third of the real jump and the band stayed as narrow as before, so it was still wrong on 81% of the promo days.
  The model does not widen its uncertainty when the text is vague; nothing in the output says "size unknown".
- **Irrelevant text was left out.** The translator returned no statements for 8 of 9 series (one got a harmless
  "repeats every 7 steps"), and the medians moved by 0.6 enquiries on average (max 2.0) against the no-text run.
- **Speed on CPU:** 0.5 s for all 9 no-text forecasts; 5-16 s with text once the encoder is loaded (the first call
  took 4 min to load it). Translation: median 4.3 s per call.

![forecasts](media/steering.png)

## What didn't work, and limits

- **Correction, 17 December 2026.** The Claude calls on this page went through a Claude Code account that adds its own
  standing instructions to every request, on top of the prompt shown here. They ask for caution and for checking
  things. This page did not say so before. It was the same for all 27 translator calls, and the task is turning a
  sentence into fixed fields, so a large effect is unlikely but was not tested.
- The text path has no "can't tell" output: when the sentence has no magnitude the translator still writes one, and
  the forecaster trusts it. For a client report the sentence must carry the number (or you add it from the plan).
- Translating is one LLM call per series per forecast. Fine for a report with a few series; the 65 KB system prompt
  makes each call cost about $0.11-0.41 at list price (Claude Code's notional figure; included in a plan here).
- Only `chronos-3-small`, one translator model, one run, synthetic series with a clean weekly pattern. Real lead
  series are noisier and the pause effect is never exactly two thirds. No comparison with Chronos-2 or a statistical
  baseline tonight.
- Claude Code's `-p` mode has no caller-defined tools, so the translator asks for the tool input as raw JSON; one
  reply in 27 needed no retry, but a stricter model might need the `max_attempts` loop.
- The text-guided path disables cross-series sharing (per the package docs), which this test didn't measure.

## Follow-up

- 8 Dec: [demand-lakehouse](https://github.com/thisisshivamtiwari/demand-lakehouse) (commit f98c02f) took the first
  limit above as its design rule: plan items with a size become Chronos-3 text statements built without an LLM
  translator, and items with no size are reported as unsized and left out instead of getting an invented height.
