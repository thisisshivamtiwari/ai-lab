# Can a sub-1B vision model read a weekly ad report, and leave a missing figure empty? VisionPsy2 490M vs 850M (12 Dec 2026)

> **Correction, 18 December 2026.** This page said chat compression "barely mattered for reading". The totals are
> close (the 850M got 67/72 fields right on clean images and 66/72 on chat-forwarded ones), but the kind of error
> split by condition. All 6 of the 850M's wrong money figures were on chat-forwarded images and none on clean ones:
> clicks copied into spend 3 times, and spend filled in as revenue on 3 reports with no revenue (the clean copies of
> those 3 reports correctly gave null). All 5 of its wrong dates were on clean images. So for the 850M, compression
> is where the wrong money came from. The 490M read 72/72 on both. Counted from `out/VisionPsy2-850M.jsonl` and
> `truth.json` with the rules in `score.py`; no code or results were changed.

## What launched
Tether AI Research (QVAC) released **VisionPsy2** on 3 Dec 2026: two small open vision-language models for phones and
laptops. VisionPsy2-850M keeps the full Qwen3.5-0.8B architecture; VisionPsy2-490M is pruned from it (24 to 16 layers,
narrower MLPs, non-Latin tokens removed). Both are Apache 2.0, not gated, and load in plain `transformers` (also GGUF).
The vendor reports a 26-benchmark average of 69.30 (850M) and 60.98 (490M), including DocVQA 95.55 and 92.26, from its
own VLMEvalKit runs with a Qwen3.6-27B judge. Independent coverage notes those results are not yet reproduced.

- Official: https://huggingface.co/blog/qvac/visionpsy2-blog (model cards: https://huggingface.co/qvac/VisionPsy2-850M,
  https://huggingface.co/qvac/VisionPsy2-490M)
- Second source: https://letsdatascience.com/news/tether-ai-research-releases-visionpsy2-sub-1b-on-device-visi-0f4f96b5

The card notes the models are released "for research and educational exploration" alongside the Apache 2.0 licence.
Check the cards yourself before relying on them.

## What we tried
A common small-business job: someone forwards a screenshot of last week's ads report and a pipeline has to turn it into
numbers. Two things matter: the figures must be exact, and a figure that is **not on the report** must come back empty,
not invented. We tested both models on that one task.

- **Reports:** 24 synthetic screenshots = 12 weekly ads reports x 2 conditions. Each report is a made-up business (a
  dental clinic, a gym, a hotel, a shop, a physio, a bakery) with 3 to 5 campaigns, four summary tiles (spend, clicks,
  leads, cost per lead) and a campaign table. **Half the reports show a "Booked revenue" tile and half do not**, so for
  those 12 the right answer for revenue is null. Everything is made up by `generate.py`; no real business or ad account.
- **Conditions:** clean (1280x720 PNG) and chat-forwarded (scaled to 60%, JPEG quality 35), the way a screenshot looks
  after a messaging app.
- **Prompt (same for both, one turn):** return only JSON with `week_start` (YYYY-MM-DD), `total_spend`, `total_clicks`,
  `total_leads`, `cost_per_lead`, `revenue`; numbers without currency signs or commas; "If a figure is not shown in the
  report, use null. Do not calculate figures that are not shown."
- **Run:** `transformers` 5.9.0, bfloat16 on the Apple M2 GPU (MPS), greedy decoding, 160 new tokens, one run each.
- **Score:** 6 fields per report, 144 per model. "Read right" means the value is right after we strip `£` and commas and
  parse the date in any common format. "In the format we asked for" means right *and* already a JSON number, an ISO date
  or JSON `null`, with no clean-up needed.

Reproduce: `./run.sh` (needs `uv`; downloads about 2.7 GB of weights plus PyTorch).

## Results (our small test, not a benchmark)

![VisionPsy2 on ad reports](media/ad-report-numbers.png)

| 24 reports, 144 fields per model | VisionPsy2-490M (pruned) | VisionPsy2-850M |
|---|---|---|
| Fields read right (after clean-up) | 144/144 | 133/144 |
| Clean images / chat-forwarded images | 72/72, 72/72 | 67/72, 66/72 |
| Fields already in the asked format | 0/144 | 32/144 |
| Revenue left empty when the report had none | 12/12 (as the string "None") | 9/12 (JSON null) |
| Revenue made up when the report had none | 0/12 | 3/12 |
| Revenue read right when shown | 12/12 | 12/12 |
| Week start date right | 24/24 (kept as "02 Nov 2026") | 19/24 |
| Median seconds per image (M2, MPS) | 3.3 | 5.4 |

What we saw:
- **The smaller, pruned model read every figure, and the bigger one did not.** 490M got all 144 fields right once we
  cleaned its output. 850M got 133: on three chat-forwarded reports it copied the clicks total into spend (`3771` for
  £1,918.42), and on three of the reports without revenue it filled revenue with the spend figure (`1918.42`,
  `2008.46`, `2083.10`). Those three are made-up revenue that looks exactly like a real number.
- **The 490M ignored the format we asked for, every time.** All 120 of its numeric answers came back as strings, 70 of
  them still with `£` or commas (`"£1,918.42"`), dates as `"02 Nov 2026"`, and a missing revenue as the string
  `"None"`. A pipeline that checks `value is None` would store the word "None" as revenue. It needs a clean-up step.
- **The 850M tried to follow the format, and that is where its dates broke.** It wrote 11 dates as ISO; 5 of those were
  wrong (`2026-01-02` for 2 Nov 2026, `2026-09-09` for 9 Nov 2026). When it left the date as printed, it was right every
  time. Converting is a second job on top of reading, and the small model did it worse than the reading.
- **Two arithmetic checks caught every wrong 850M report (dates aside).** Spend divided by leads should equal the cost
  per lead on the report, and a revenue equal to another figure on the same report is suspect. These flagged 5/5 of
  the 850M reports with a wrong figure and 0 of the 43 right ones (19 from the 850M, 24 from the 490M; `score.py`). They need no second model. They
  cannot catch a wrong date; asking for the end date as well and checking the 6-day gap would.
- **Chat compression barely mattered for reading.** The 850M's spend mix-ups were all on chat-forwarded images; the
  490M read the compressed images as well as the clean ones.

## What didn't work
- The 850M processor printed "`enable_thinking` is not a valid argument for this processor and will be ignored". The
  card asks for `enable_thinking=False`. No answer contained any reasoning text, so we kept the runs, but we could not
  confirm the flag took effect for the 850M.
- One prompt, one run, greedy decoding, one report layout. A different layout, a real ad platform's export or a prompt
  with an example answer could change both models' results, especially the format following.
- 12 reports without revenue is a small count: "3/12 made up" says the failure exists, not how often it happens.
- We did not run the GGUF builds the vendor recommends for phones; quantisation may change these numbers.
