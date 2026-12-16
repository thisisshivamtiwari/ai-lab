#!/bin/sh
# One command: 98 public ArmnetBench clips -> start/end frames -> Qwen3.5-2B (MLX) in 4 setups -> Claude Haiku 5.5
# reference via Claude Code -> scores -> chart. Needs uv, ffmpeg, Apple silicon, and a Claude Code login for the reference.
set -e
cd "$(dirname "$0")"
uv sync -q
mkdir -p data
[ -f data/so101.parquet ] || curl -sL -o data/so101.parquet \
  "https://huggingface.co/datasets/armnet/armnetbench_v01_robometer/resolve/main/so101/train-00000-of-00001.parquet"
uv run python select_episodes.py
uv run python frames.py
for v in full crop; do
  for o in plain swapped; do
    uv run python judge.py --view "$v" --order "$o"
    uv run python claude_judge.py --view "$v" --order "$o"
  done
done
uv run python score.py
uv run python crop_sheet.py
uv run python chart.py "armnetbench/ring_insert/pi0/eval_debug_task_cell_1_08h29m_30-jun-2026/ep000009/front"
