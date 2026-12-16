"""Pick a balanced sample of robot-policy episodes from ArmnetBench v0.1 (SO-101, Apache-2.0) and download their front-camera clips."""
import pathlib
import urllib.request

import pandas as pd

REPO = "https://huggingface.co/datasets/armnet/armnetbench_v01_robometer/resolve/main/"
PER_CLASS_PER_TASK = 7
SEED = 16

d = pd.read_parquet("data/so101.parquet").drop(columns=["lang_vector"])
d["task_dir"] = d.frames.str.split("/").str[1]
d["policy"] = d.frames.str.split("/").str[2]
d = d[d.frames.str.endswith("_front.mp4") & (d.policy != "teleoperated") & d.quality_label.isin(["successful", "failure"])]

# cable_clip has no robot-policy successes (all its successes are teleoperated), so it drops out here
both = d.groupby("task_dir").quality_label.nunique()
d = d[d.task_dir.isin(both[both == 2].index)]
picks = d.groupby(["task_dir", "quality_label"]).sample(PER_CLASS_PER_TASK, random_state=SEED).reset_index(drop=True)
picks["label"] = (picks.quality_label == "successful").map({True: "success", False: "failure"})
picks["clip"] = "data/clips/" + picks.frames.str.replace("/", "__")
pathlib.Path("data/clips").mkdir(parents=True, exist_ok=True)
for row in picks.itertuples():
    if not pathlib.Path(row.clip).exists():
        urllib.request.urlretrieve(REPO + row.frames, row.clip)
picks[["id", "task_dir", "policy", "task", "label", "frames", "clip"]].to_csv("episodes.csv", index=False)
print(picks.groupby(["task_dir", "label"]).size().unstack())
print(picks.policy.value_counts())
