"""How many tokens does the same sentence cost in ten Indian languages, and does Indic Shift close the gap?

Every sentence of Google's WMT24++ set (English source, human post-edited translation) is counted with five
tokenizers: OpenAI o200k (GPT-4o and later), Qwen3, Sarvam-1, and Chariot's Indic Shift 131K and 262K. We
also check that each tokenizer gives the text back exactly, and the two serving traps the Indic Shift README
warns about (decoding token by token, and encoding a document line by line).

    uv run run.py            # counts everything, writes results/*.json and media/token_tax.png
    uv run run.py --chart    # only redraws media/token_tax.png from results/summary.json
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
CHART = HERE / "media" / "token_tax.png"

WMT_REVISION = "fd7405c06494bc66a57b25f55d217a72f96e60dc"
QWEN_REVISION = "c1899de289a04d12100db370d81485cdf75e47ca"
SARVAM_REVISION = "e9607337286ddf496d4a2562b194e489dcf3feea"

# WMT24++ pair -> name; nine Brahmic scripts plus Urdu (Perso-Arabic), which Indic Shift does not remap
LANGS = {
    "hi_IN": "Hindi",
    "mr_IN": "Marathi",
    "bn_IN": "Bengali",
    "pa_IN": "Punjabi",
    "gu_IN": "Gujarati",
    "ta_IN": "Tamil",
    "te_IN": "Telugu",
    "kn_IN": "Kannada",
    "ml_IN": "Malayalam",
    "ur_PK": "Urdu",
}
TOKENIZERS = ["o200k", "qwen3", "sarvam1", "indic-shift-131k", "indic-shift-262k"]
LABELS = {
    "o200k": "OpenAI o200k",
    "qwen3": "Qwen3",
    "sarvam1": "Sarvam-1",
    "indic-shift-131k": "Indic Shift 131K",
    "indic-shift-262k": "Indic Shift 262K",
}


def load_pairs(lang: str) -> list[dict]:
    from huggingface_hub import hf_hub_download

    path = hf_hub_download("google/wmt24pp", f"en-{lang}.jsonl", repo_type="dataset", revision=WMT_REVISION)
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]
    return [r for r in rows if not r["is_bad_source"] and r["domain"] != "canary"]


class Tok:
    """One interface over the three libraries: encode, decode, decode one id at a time."""

    def __init__(self, name: str):
        self.name = name
        self.stream = None
        if name == "o200k":
            import tiktoken

            enc = tiktoken.get_encoding("o200k_base")
            self.encode = lambda s: enc.encode(s, disallowed_special=())
            self.decode = enc.decode
        elif name.startswith("indic-shift"):
            import indic_shift

            tok = indic_shift.load(name.split("-")[-1])
            self.encode = tok.encode
            self.decode = tok.decode
            self.stream = tok.stream_decoder
        else:
            from huggingface_hub import hf_hub_download
            from tokenizers import Tokenizer

            repo, rev = (
                ("Qwen/Qwen3-0.6B", QWEN_REVISION) if name == "qwen3" else ("sarvamai/sarvam-1", SARVAM_REVISION)
            )
            tok = Tokenizer.from_file(hf_hub_download(repo, "tokenizer.json", revision=rev))
            self.encode = lambda s: tok.encode(s, add_special_tokens=False).ids
            self.decode = lambda ids: tok.decode(ids, skip_special_tokens=False)

    def per_token_text(self, ids: list[int]) -> str:
        """What a naive server prints: each id decoded on its own, joined."""
        return "".join(self.decode([i]) for i in ids)

    def streamed_text(self, ids: list[int]) -> str:
        dec = self.stream()
        return "".join(dec.step(i) for i in ids) + dec.flush()


def words(s: str) -> int:
    return len(s.split())


def run() -> dict:
    toks = {name: Tok(name) for name in TOKENIZERS}
    summary: dict = {"langs": {}, "english": {}, "traps": {}}
    english_done = False
    eng = {name: {"tokens": 0, "exact": 0} for name in TOKENIZERS}
    eng_words = 0
    traps = {name: defaultdict(int) for name in TOKENIZERS}

    for lang, lname in LANGS.items():
        rows = load_pairs(lang)
        per = {}
        tgt_words = sum(words(r["target"]) for r in rows)
        for name, tok in toks.items():
            src_tokens = tgt_tokens = exact = 0
            for r in rows:
                s_ids = tok.encode(r["source"])
                t_ids = tok.encode(r["target"])
                src_tokens += len(s_ids)
                tgt_tokens += len(t_ids)
                exact += tok.decode(t_ids) == r["target"]
                if not english_done:
                    eng[name]["tokens"] += len(s_ids)
                    eng[name]["exact"] += tok.decode(s_ids) == r["source"]
                # serving traps, on the Indic text
                traps[name]["sentences"] += 1
                traps[name]["per_token_ok"] += tok.per_token_text(t_ids) == r["target"]
                if tok.stream:
                    traps[name]["stream_ok"] += tok.streamed_text(t_ids) == r["target"]
            per[name] = {
                "english_tokens": src_tokens,
                "indic_tokens": tgt_tokens,
                "tax_vs_english": round(tgt_tokens / src_tokens, 3),
                "tokens_per_word": round(tgt_tokens / tgt_words, 3),
                "round_trip_exact": exact,
            }
        for name in TOKENIZERS:
            per[name]["fewer_than_o200k"] = round(per["o200k"]["indic_tokens"] / per[name]["indic_tokens"], 3)

        # documents encoded line by line vs whole (the README's "encode a document whole" rule)
        docs = defaultdict(list)
        for r in rows:
            docs[r["document_id"]].append((r["segment_id"], r["target"]))
        doc_stats = {}
        for name, tok in toks.items():
            changed = longer = 0
            for segs in docs.values():
                lines = [t for _, t in sorted(segs)]
                doc = "\n".join(lines)
                whole = tok.encode(doc)
                chunked: list[int] = []
                for k, line in enumerate(lines):
                    chunked += tok.encode(line)
                    if k < len(lines) - 1:
                        chunked += tok.encode("\n")
                changed += tok.decode(chunked) != doc
                longer += len(chunked) - len(whole)
            doc_stats[name] = {
                "docs": len(docs),
                "decode_wrong_when_chunked": changed,
                "extra_tokens_when_chunked": longer,
            }

        summary["langs"][lang] = {
            "name": lname,
            "sentences": len(rows),
            "indic_words": tgt_words,
            "tokenizers": per,
            "documents": doc_stats,
        }
        english_done = True
        eng_words = sum(words(r["source"]) for r in rows)
        eng_n = len(rows)
        print(lname, {n: per[n]["tax_vs_english"] for n in TOKENIZERS}, flush=True)

    summary["english"] = {
        "sentences": eng_n,
        "words": eng_words,
        "tokenizers": {n: {**eng[n], "tokens_per_word": round(eng[n]["tokens"] / eng_words, 3)} for n in TOKENIZERS},
    }
    summary["traps"] = {n: dict(v) for n, v in traps.items()}
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
    return summary


def chart(summary: dict) -> None:
    """One bar per tokenizer: tokens for all translated sentences, against the English originals."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 11, "axes.edgecolor": "#b5b4ad"})
    langs = summary["langs"].values()
    totals = {n: sum(l["tokenizers"][n]["indic_tokens"] for l in langs) for n in TOKENIZERS}
    english = len(LANGS) * summary["english"]["tokenizers"]["o200k"]["tokens"]
    order = sorted(TOKENIZERS, key=totals.get, reverse=True)
    fig, ax = plt.subplots(figsize=(10, 5), dpi=160)
    fig.patch.set_facecolor("#fcfcfb")
    ax.set_facecolor("#fcfcfb")
    ys = range(len(order))
    ax.barh(ys, [totals[n] / 1000 for n in order], height=0.62, color="#2a78d6", zorder=2)
    for y, n in zip(ys, order):
        ratio = totals[n] / english
        ax.text(
            totals[n] / 1000 + 25,
            y,
            f"{totals[n] / 1000:,.0f}k  ({ratio:.2f}x the English)",
            va="center",
            color="#0b0b0b",
            fontsize=10,
        )
    ax.axvline(english / 1000, color="#52514e", lw=1.2, ls="--", zorder=3)
    ax.text(
        english / 1000 + 15,
        len(order) - 0.45,
        f"English originals, o200k: {english / 1000:,.0f}k",
        color="#52514e",
        fontsize=9.5,
        va="bottom",
    )
    ax.set_yticks(list(ys))
    ax.set_yticklabels([LABELS[n] for n in order], color="#0b0b0b")
    ax.set_xlabel("thousand tokens", color="#52514e")
    ax.set_xlim(0, max(totals.values()) / 1000 * 1.32)
    ax.set_ylim(-0.6, len(order) - 0.1)
    ax.grid(axis="x", color="#ecebe6", lw=1)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    n_sent = summary["english"]["sentences"]
    fig.suptitle(
        f"Tokens to send the same {n_sent * len(LANGS):,} sentences in 10 Indian languages",
        x=0.02,
        ha="left",
        color="#0b0b0b",
        fontsize=13.5,
    )
    fig.text(
        0.02,
        0.905,
        f"WMT24++ ({n_sent} sentences each: Hindi, Marathi, Bengali, Punjabi, Gujarati, Tamil, Telugu, "
        "Kannada, Malayalam, Urdu). Our small test, not a benchmark.",
        color="#52514e",
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    CHART.parent.mkdir(exist_ok=True)
    fig.savefig(CHART, facecolor=fig.get_facecolor())
    print("chart:", CHART)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--chart", action="store_true", help="only redraw the chart from results/summary.json")
    args = p.parse_args()
    summary = json.loads((RESULTS / "summary.json").read_text()) if args.chart else run()
    chart(summary)


if __name__ == "__main__":
    main()
