# Does Cohere's new 450M speech-to-text write £45, 07:45 and QX7-42B right? And does its "clean" mode change the numbers? (2026-12-08)

> **Correction, 18 December 2026.** The scorer copied from 19 Nov removed spaces before matching, so "15m" matched "15
> meters": Nano's "2H 15 meters" (Daniel clean and noisy, Karen noisy, both modes) was counted as right. `evaluate.py`
> now matches whole tokens (it still accepts "2.4 gigabyte", which the old rule let through via "2.4 gig"), and the
> Rumble and Whisper rows are read from the re-scored 19 Nov summary (see the correction there). Only the scoring was
> re-run, from the saved `results/transcripts.jsonl`; the model was not run again. Corrected counts, n=102, clean /
> noise: Nano verbatim and clean 96 / 92 (was 97 / 94); Rumble 96 / 92 (was 96 / 93); Whisper 99 / 87 (was 100 / 88).
> All 36 sentences, n=108: Nano 99 / 93 (was 100 / 95); Rumble 96 / 92 (was 96 / 93); Whisper 101 / 87 (was 102 / 88).
> Nano is now level with Rumble in both conditions, not ahead in noise; it is 3 behind Whisper on clean speech and 5
> ahead in noise. The reading "level, within a handful of sentences" holds. `results/summary.json` and
> `media/written.png` are regenerated; the table and point 1 below, and `post-kit.md`, still show the old numbers, and
> `uv run evaluate.py` now gives the corrected ones.

**Launch.** Cohere [Transcribe 2 and Transcribe 2 Nano](https://cohere.com/blog/transcribe-2) (7 Dec 2026): open
speech-recognition models, 2B and 450M parameters, Apache 2.0, 14 languages, word timestamps, and a new
`transcript_mode`: `verbatim` (the default, keeps "uh" and repeated words) or `clean` (drops them, for dictation).
Cohere reports Nano at 5.22% English word error rate on the Open ASR Leaderboard's 7 public sets (their number).
Second source: [TechCrunch, 7 Dec 2026](https://techcrunch.com/2026/12/07/cohere-updates-its-open-source-transcription-model-launches-a-nano-version/).
Model card: [CohereLabs/cohere-transcribe-2.0-nano](https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano) (912 MB).

**Why this test.** A word error rate doesn't tell you whether a transcriber writes a price as "£45" or "45 pounds",
or a booking code as "QX7-42B" or "QX7 negative 42B". On 19 Nov this lab scored exactly that on
[Rumble-2-Flash and Whisper](../2026-11-19-asr-number-writing/). The 216 clips from that night are still on disk, so
Nano can be scored on the same audio with the same scorer, and its two modes can be compared clip by clip. The 2B
model is 4.3 GB and stayed out: this lab's cap is 4 GB per experiment on an 8 GB Mac.

## What we tried

- The 19 Nov clips: 36 made-up sentences (prices, dates, times, decimals, codes, units, ordinals, abbreviations,
  large numbers), spoken by three macOS `say` voices (Daniel en_GB, Samantha en_US, Karen en_AU) = 108 clean clips,
  plus a copy of each with white noise at 5 dB SNR. `run.py` reads them from the 19 Nov folder.
- Nano in `verbatim` mode and in `clean` mode on every clip: 432 transcripts. Greedy decoding, language fixed to
  English, transformers main at commit `4dd334ed329f` (the model's code is not in a release yet), torch 2.15.0,
  float32 on Apple-silicon MPS. One run each.
- **Written score**, unchanged from 19 Nov: a sentence passes only if every key value appears in the raw transcript in
  a form a person would type ("£45", "7:45", "QX7-42B", "2.4 GB"). Case, spaces, thousands commas and full stops are
  ignored; decimal points are not. Two sentences ("chapters 3-7", "a ratio of 3:1") are excluded from the chart
  because the voices never spoke the separator (found on 19 Nov), leaving 34 sentences, n=102 per bar.
- A side check, `fillers.py`: three sentences stuffed with "um", "uh", "the, the" and "from, uh, from", same three
  voices, both modes (9 clips), because the 216 number clips contain no fillers at all.

## Results (our small test, not a benchmark)

![written score](media/written.png)

| sentences with every number written right | clean speech (n=102) | 5 dB white noise (n=102) | all 36, clean / noise (n=108) | seconds per clip |
|---|---|---|---|---|
| Cohere Transcribe 2 Nano, verbatim | 97 | 94 | 100 / 95 | 0.66* |
| Cohere Transcribe 2 Nano, clean | 97 | 94 | 100 / 95 | 0.41 |
| Rumble-2-Flash 0.5B, digits on (19 Nov) | 96 | 93 | 96 / 93 | 0.23 |
| Whisper large-v3-turbo 0.8B (19 Nov) | 100 | 88 | 102 / 88 | 1.2 |

Same clips and scorer for all four rows. The 19 Nov rows are copied from that folder's summary, not re-run, and
used different runtimes (transformers 5.23 on MPS fp16; mlx-whisper), so the speed column compares *setups on this
laptop*, not models. *The verbatim pass ran first and includes the MPS warm-up (the first clip took 5 s).

1. **Nano is level with the others on clean speech and the steadiest in noise, within a handful of sentences.**
   97 vs 96 and 100 clean; 94 vs 93 and 88 in noise. With 102 synthetic clips per bar none of these gaps says one
   model is better. The honest reading: a 450M model that fits in 1 GB writes numbers about as well as Whisper
   large-v3-turbo here, and loses less in white noise.
2. **The two modes wrote the same text on all 216 number clips.** Not one character differed. That is expected:
   `say` never says "um". Clean mode is about fillers, not number formatting, on this audio.
3. **The side check shows what clean mode does, and one thing it changed that it shouldn't have.** On the 9
   filler clips it removed "Um", "uh", "er", the stutter "the, the" and the restart "from, uh, from" (9/9 clips),
   and kept "I think" and "let me see", which are words, not fillers. It leaves a dangling comma behind
   ("The invoice total is, £1,249.50"). But in the sentence "The fee rose from, uh, from £45 to, let me see, £60",
   Daniel and Karen were written as "45 pounds" and "60 pounds" in *both* modes, where the same voices reading the
   plain sentence on 19 Nov's clip got "£45" and "£60". So fillers around a price changed how the price was written,
   not the mode. 2 voices, 1 sentence: a thing to watch, not a finding. Every transcript: `results/fillers.json`.
4. **The errors are the same small, specific kind as on 19 Nov.**
   - Daniel's "3 March 2027" came out as "the third of March, 2027" in both conditions: correct words, not the
     typed form. Whisper and Rumble wrote "3rd of March".
   - Samantha's "£" is spoken as "British pounds" by macOS, and Nano writes exactly that ("45 British pounds");
     Rumble did the same on 19 Nov, Whisper wrote "£45".
   - Samantha's booking code came out "QX7 negative 42B" (clean and noisy), as it did with Rumble. Two models
     agreeing suggests the voice really says "negative" for the hyphen; Whisper repaired it to "QX7-42B".
   - Karen's "2h 15m" became "two H 15 meters": the unit abbreviation misread that also tripped two TTS models in
     this lab (16 and 17 Nov).
   - In noise: "chapter 37" for "3-7" (Daniel, Samantha), "B 80490 ... Bate 23" for "BA2490 ... gate 23" and "APR
     returns JSOLM" for "API returns JSON" (Karen), "you take time" for "UK time" (Samantha).
   Every failure with what was heard: `results/summary.json`. Every transcript: `results/transcripts.jsonl`.

## What didn't work, and limits

- Synthetic voices are clean and regular; real callers aren't, and real callers do say "um". These are upper bounds
  for the number test and a tiny peek for the filler test.
- No Transcribe 2 (2B) run: 4.3 GB of weights is over this lab's limit. Cohere reports it at 4.39% vs Nano's 5.22%
  WER (their numbers); whether the number writing differs is untested here.
- Word timestamps, the other new feature, were not tested.
- The transformers install from git main failed twice on a flaky connection and the 912 MB download stalled in the
  Hub client; the pinned zip archive of the commit and a plain `curl` resume fixed both. Pin a commit, not `main`.

## Reproduce

```bash
uv run run.py        # transcribes the 216 clips from ../2026-11-19-asr-number-writing/results/audio in both modes
uv run evaluate.py   # writes results/summary.json and media/written.png
uv run fillers.py    # the 9-clip filler side check (macOS say + ffmpeg) -> results/fillers.json
```

macOS with Apple silicon (the clips come from `say`; the model runs on MPS, CPU works at about 1 s a clip).
Make the clips first with the 19 Nov `run.py` if the audio folder is empty. All sentences, names and codes are
made up. Model weights were deleted after the run.
