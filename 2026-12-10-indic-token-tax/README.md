# The same sentence in ten Indian languages: how many tokens, and does Indic Shift close the gap? (2026-12-10)

**Launch.** Chariot, [Indic Shift](https://github.com/Chariot-AI/indic-shift) (Apache 2.0): a byte-level BPE
tokenizer for India's 22 scheduled languages, in 262K and 131K vocabularies. Before BPE, a small reversible
transform maps the letters of ten Brahmic scripts (क, ক, ਕ, ક, କ, க, క, ಕ, ക, Meetei Mayek) to one shared set of
symbols plus a script marker, so word pieces are learned once for several scripts; decoding restores the exact
text. Chariot's [post](https://chariot.in/news/indic-shift/) is dated 2 Dec 2026 and the package `indic-shift`
1.0.0 has been on PyPI since 26 Nov; the open-source release was covered on 10 Dec 2026 by
[Analytics India Magazine](https://analyticsindiamag.com/ai-news/chariot-open-sources-indic-shift-to-reduce-token-use-across-22-indian-languages).
Their claim, on the IN22-Gen benchmark: the 262K version uses 2.5x fewer tokens than OpenAI's o200k, 5x fewer than
Llama 3.1 and Qwen3, 1.73 tokens a word on average.

**Why it matters.** Tokens are what you pay for and what fills the context window. If the same message costs
twice as many tokens in Tamil as in English, every Tamil user gets a smaller context and a bigger bill.

## What we tried

- Text: Google's [WMT24++](https://huggingface.co/datasets/google/wmt24pp) (Apache 2.0, not gated, revision
  `fd7405c`), English news, social, speech and literary sentences with human post-edited translations. The ten
  Indian languages it has: Hindi, Marathi, Bengali, Punjabi, Gujarati, Tamil, Telugu, Kannada, Malayalam (nine
  Brahmic scripts) and Urdu (Perso-Arabic, which Indic Shift leaves as plain bytes). 960 sentences per language
  after dropping the canary row and the 37 rows the dataset marks `is_bad_source`; 9,600 translations in total,
  and the same 960 English originals behind every language. We used WMT24++ because IN22-Gen, the set Chariot
  reports on, is gated on Hugging Face and this lab does not accept terms on anyone's behalf.
- Five tokenizers, all on CPU: OpenAI `o200k_base` (tiktoken 0.14.0, GPT-4o and later), Qwen3 (`Qwen/Qwen3-0.6B`
  `tokenizer.json`, revision `c1899de`), Sarvam-1 (`sarvamai/sarvam-1`, Sarvam's 2024 Indic model, revision
  `e960733`), and Indic Shift 131K and 262K (`indic-shift` 1.0.0). No special tokens added.
- Measured, per tokenizer and language: tokens for each translation and for its English original; whether
  `decode(encode(text))` gives the exact same string back; and the two serving traps the Indic Shift README warns
  about: decoding one token at a time, and encoding a multi-line document line by line and joining the ids.

`uv run run.py` (about 30 s on an M2) downloads the text and tokenizer files, counts everything and writes
`results/summary.json` and `media/token_tax.png`.

## Results (our small test, not a benchmark)

![token totals](media/token_tax.png)

Tokens for the 960 translated sentences in each language (lower is cheaper):

| language | o200k | Qwen3 | Sarvam-1 | Indic Shift 131K | Indic Shift 262K | 262K vs o200k |
|---|---|---|---|---|---|---|
| Hindi | 64,601 | 183,105 | 57,542 | 51,998 | 48,381 | 1.33x fewer |
| Marathi | 74,329 | 181,554 | 54,613 | 48,646 | 44,013 | 1.69x fewer |
| Bengali | 63,374 | 190,158 | 63,431 | 47,735 | 43,157 | 1.47x fewer |
| Punjabi | 98,016 | 283,962 | 60,686 | 52,598 | 48,553 | 2.02x fewer |
| Gujarati | 68,983 | 265,830 | 57,262 | 50,516 | 46,261 | 1.49x fewer |
| Tamil | 79,418 | 254,274 | 57,197 | 51,898 | 45,607 | 1.74x fewer |
| Telugu | 77,891 | 290,368 | 61,216 | 53,101 | 46,664 | 1.67x fewer |
| Kannada | 73,920 | 271,444 | 55,047 | 49,458 | 43,727 | 1.69x fewer |
| Malayalam | 75,453 | 288,362 | 62,656 | 54,536 | 47,833 | 1.58x fewer |
| Urdu | 64,122 | 129,598 | 331,630 | 53,728 | 49,621 | 1.29x fewer |
| *English originals (the same 960)* | *40,372* | *41,601* | *48,257* | *40,909* | *39,703* | |

1. **Indic Shift 262K was the cheapest tokenizer in all ten languages.** Over the 9,600 translations it needed
   464k tokens against o200k's 740k: 1.6x fewer overall, 1.29x (Urdu) to 2.02x (Punjabi) per language. The
   translations cost 1.15x the English originals in o200k tokens, against 1.83x with o200k itself. The 131K
   version was 11% behind the 262K one and still beat every other tokenizer in every language.
2. **We could not reproduce "2.5x fewer than o200k", and we are not testing the same thing.** Chariot's figure is
   on IN22-Gen across 22 languages; WMT24++ has only the ten biggest, where o200k is likely least bad. Our average
   for the 262K version was 1.56 tokens a word across the ten (Chariot: 1.73 across 22), o200k's 2.50.
3. **No English penalty.** On the 960 English originals the 262K version used 39,703 tokens, 1.7% fewer than
   o200k (40,372). The 131K one used 1.3% more.
4. **Qwen3 was the expensive one: 2.34M tokens for the translations, 3.2x o200k** and 5.8x the English
   originals in o200k tokens. Against its own English count, a translation cost 3.1x (Urdu) to 7.0x (Telugu). That
   is in the direction of Chariot's "5x fewer than Qwen3".
5. **Sarvam-1 (2024) is close on Brahmic scripts and falls over on Urdu.** It beat o200k in 8 of 9 Brahmic
   languages (tied on Bengali), but needed 331,630 tokens for Urdu, 5.2x o200k, so its overall total is worse
   than o200k's. Indic Shift doesn't remap Urdu either, but its byte-level BPE still learned Urdu well.
6. **Every tokenizer but one gave the exact text back.** o200k, Sarvam-1 and both Indic Shift versions returned
   all 9,600 translations and 960 originals byte for byte. Qwen3 returned 1,226 translations differently, all of
   them because its tokenizer normalises text to Unicode NFC (703 of the 960 Bengali translations in WMT24++ are
   not stored in NFC, for example য় written as য + ়). Nothing visible is lost, but string comparisons, offsets
   and hashes against the original will not match.
7. **The two traps are real, and the package's own stream decoder avoids them.**
   - Decoding one token at a time and joining the pieces, as a naive server would, gave the right text for 48 of
     9,600 translations with Indic Shift 262K: each piece loses its leading space, so
     "पुराने को नए रंग में" comes out as "पुरानेकोनएरंगमें". With o200k the same naive loop gave 6,489 of 9,600 (it
     breaks only where one character is split across tokens). The package's `StreamDecoder` gave 9,600 of 9,600.
   - Encoding a multi-line document line by line (one `encode()` per line, joined with a newline's ids) and
     decoding it gave wrong text for every one of the 59 multi-line documents in every language with Indic Shift:
     a space appears at the start of each line that begins with a letter. Sarvam-1's tokenizer did the same
     (59/59); o200k did not (0). The README says to encode a document whole, and it is right to put it first.

Per language and tokenizer, with round-trip counts and the document test: `results/summary.json`.

## What didn't work, and limits

- One public set, 960 sentences per language, ten of the 22 languages Indic Shift targets. No Assamese, Odia,
  Sanskrit, Santali, Manipuri or the other smaller languages, which is where Chariot's larger numbers may come from.
- WMT24++ translations are news, social, speech and literary text. Chat, code-mixed Hinglish, romanised Indic and
  tool calls were not tested; Chariot claims wins there too, without numbers.
- Fewer tokens is only half the story. Whether a model trained on Indic Shift is better at the same compute is
  Chariot's other claim, and it needs a trained model to test; we only counted tokens.
- We compared tokenizers, not models or prices: o200k is what OpenAI's current models use, but Gemma, Llama and
  Sarvam's newer models were left out because their tokenizers are gated or not published as one file.
- One run. Tokenizers are deterministic, so a rerun gives the same numbers.

## Reproduce

```bash
cd 2026-12-10-indic-token-tax
uv run run.py            # about 30 s; downloads ~20 MB of text and tokenizer files
uv run run.py --chart    # redraw the chart from results/summary.json
```
