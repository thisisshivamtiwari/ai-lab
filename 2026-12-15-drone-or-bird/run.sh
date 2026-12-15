#!/bin/sh
# One command: 100 public clips -> RF-DETR Nano on 10 labelled frames each -> scores -> chart. Needs uv; ~400 MB of downloads.
set -e
cd "$(dirname "$0")"
uv sync -q
uv run python fetch.py 25
uv run python run.py
uv run python score.py
uv run python chart.py
