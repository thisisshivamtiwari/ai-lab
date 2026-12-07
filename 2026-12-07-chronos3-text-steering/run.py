"""Forecast 9 synthetic lead series 14 days ahead, without text and with three texts (a planned ad pause, a
promotion, an irrelevant note), using Chronos-3-small on CPU and Claude Code as the translator.

    uv run run.py                 # translations go to results/texts_<scenario>.json (reused if present), forecasts
                                  # to results/forecasts.parquet
"""
import json
import sys
import time
from pathlib import Path

import pandas as pd
import torch
from chronos import Chronos3Pipeline
from chronos.chronos3.text import ForecastTexts

from common import ClaudeCodeTranslator

MODEL = "amazon/chronos-3-small"
H = 14
Q = [0.1, 0.5, 0.9]
RES = Path("results")


def main() -> None:
    torch.manual_seed(0)
    df = pd.read_parquet("data/series.parquet")
    scen = json.load(open("data/scenarios.json"))
    pipe = Chronos3Pipeline.from_pretrained(MODEL, device_map="cpu")
    translator = ClaudeCodeTranslator(max_workers=3, context_length=pipe.model_context_length)
    outs = []
    t = time.time()
    base = pipe.predict_df(df, prediction_length=H, quantile_levels=Q)
    base["scenario"] = "none"
    outs.append(base)
    print(f"no-text forecast {time.time() - t:.1f} s", flush=True)
    for name in ["pause", "promo", "irrelevant"]:
        path = RES / f"texts_{name}.json"
        if path.exists():
            texts = ForecastTexts.load(path)
            print(f"{name}: loaded {len(texts.items)} translations from {path}")
        else:
            per_item = {r["item_id"]: r["text"] for r in scen if r["scenario"] == name}
            t = time.time()
            texts = translator.translate_df(df, per_item, prediction_length=H)
            texts.save(path)
            print(f"{name}: translated {len(texts.items)} items, {len(texts.failures)} failures, "
                  f"{time.time() - t:.0f} s", flush=True)
            if texts.failures:
                print("  failures:", texts.failures)
        t = time.time()
        pred = pipe.predict_df(df, text=texts, prediction_length=H, quantile_levels=Q)
        pred["scenario"] = name
        outs.append(pred)
        print(f"{name}: forecast with text {time.time() - t:.1f} s", flush=True)
    pd.concat(outs).to_parquet(RES / "forecasts.parquet", index=False)
    json.dump(translator.calls, open(RES / "translator_calls.json", "w"), indent=1)
    print("done")


if __name__ == "__main__":
    main()
