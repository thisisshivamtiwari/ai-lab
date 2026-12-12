#!/bin/sh
# One command: synthetic reports -> both VisionPsy2 models -> scores -> chart. Needs uv; about 3.5 GB of downloads.
set -e
cd "$(dirname "$0")"
uv sync -q
uv run python generate.py 12
uv run python run.py qvac/VisionPsy2-490M
uv run python run.py qvac/VisionPsy2-850M
uv run python score.py
uv run python chart.py
