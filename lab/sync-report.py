"""Report bridge formats, retries and sampled timing for recent lab sessions."""

import argparse
import re
import statistics
import subprocess
from collections import defaultdict
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--since", default="5m", help="Docker log window, e.g. 5m")
args = parser.parse_args()
log = subprocess.check_output(
    ["docker", "compose", "logs", "--no-color", "--since", args.since, "ma"],
    cwd=Path(__file__).resolve().parent,
    text=True,
)
samples = defaultdict(list)
starts = {}
for line in log.splitlines():
    if "music_assistant.Squeezelite.bridge." not in line:
        continue
    at = re.search(r"\d\d:\d\d:\d\d\.\d+", line)
    message = line.split("] ", 1)[-1].split("\x1b")[0]
    if start := re.search(
        r"Sendspin stream on (.+) is (\d+ Hz / \d+ bit, sent as \w+)", message
    ):
        player, fmt = start.groups()
        starts[player] = f"{at[0]} {fmt}"
    elif report := re.search(r"(.+) is ([+-]?[\d.]+) ms off its timeline", message):
        player, value = report.groups()
        samples[player, starts.get(player, "already running")].append(float(value))
    elif any(
        term in message for term in ("restarted after", "Giving up", "startup timeout")
    ):
        print(at[0], message.split(" (prepared")[0])
print("Player-reported timing against Sendspin; no acoustic measurement.")
for (player, stream), values in samples.items():
    print(
        f"{player}: {stream}; n={len(values)}, median absolute error "
        f"{statistics.median(map(abs, values)):.2f} ms, range {min(values):+.2f} to {max(values):+.2f} ms"
    )
