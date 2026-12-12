# Post kit: ad-report-numbers (12 Dec 2026)

**The one finding:** I gave two new tiny vision models from Tether (VisionPsy2, 490M and 850M, open, run on a laptop)
24 made-up screenshots of a weekly ads report and asked for the figures as JSON, with "use null if a figure isn't
shown". The smaller, pruned 490M read all 144 figures right but ignored the format every time: `"£1,918.42"` as text,
and the word "None" for missing revenue. The bigger 850M followed the format more often and made 11 mistakes, including
3 reports where revenue wasn't shown and it filled in the spend figure as revenue. Two arithmetic checks (spend ÷ leads
= cost per lead; revenue mustn't equal another figure) caught all 5 bad 850M reports and flagged none of the good ones.

**Everyday analogy:** two interns copying figures off a printout. One copies every number perfectly but in their own
handwriting. The other types it neatly into your spreadsheet, and now and then puts the spend in the revenue box
because the revenue box was empty.

**3 facts with sources**
1. Tether AI Research (QVAC), "VisionPsy2" (3 Dec 2026): 850M and 490M on-device vision-language models, Apache 2.0;
   vendor-run 26-benchmark average 69.30 and 60.98, DocVQA 95.55 and 92.26.
   Source: https://huggingface.co/blog/qvac/visionpsy2-blog ; model card: https://huggingface.co/qvac/VisionPsy2-850M
2. Independent coverage (Dec 2026): the release and its claims, noting the benchmarks are Tether's own runs and not
   yet independently reproduced.
   Source: https://letsdatascience.com/news/tether-ai-research-releases-visionpsy2-sub-1b-on-device-visi-0f4f96b5
3. Our test (24 synthetic report screenshots: 12 reports x clean and chat-compressed; 144 fields per model; one run,
   greedy, Apple M2): read right after clean-up 490M 144/144, 850M 133/144; already in the asked format 0/144 vs
   32/144; revenue made up when the report had none 0/12 vs 3/12; 850M ISO dates 5 of 11 wrong; median 3.3 s vs 5.4 s
   an image. Source: this folder's README and out/summary.json.

**Visual:** media/ad-report-numbers.png (three panels: read right, in the asked format, revenue made up).

**Repo:** https://github.com/thisisshivamtiwari/ai-lab/tree/main/2026-12-12-ad-report-numbers

**Honest limit:** one synthetic report layout, one prompt, one run, 24 images; 3/12 shows the failure exists, not its
rate. Real ad-platform exports and a prompt with an example answer could change both results.

**Why it matters:** "read the screenshot into the spreadsheet" is the first step of a lot of small-business reporting.
A wrong-but-plausible revenue is worse than a blank, and a model's size didn't predict which one gave it. Cheap
arithmetic checks on the extracted numbers did.
