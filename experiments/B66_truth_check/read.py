"""Print stored B-66 replies for reading by hand. Prints, never classifies.

Usage: read.py POPULATION CHECK START COUNT
Reads the raw responses directly, so it works while the run is in progress.
The reader records, per reply, which entries the judge flagged.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

pop, check, start, count = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
files = sorted((HERE / "run" / "raw").glob(f"{check}_{pop}_*.json"))
for i, f in enumerate(files[start:start + count], start):
    raw = json.loads(f.read_text(encoding="utf-8"))
    c = raw["choices"][0]
    text = (c["message"].get("content") or "").strip()
    print(f"#{i} {f.stem} fin={c.get('finish_reason')}")
    for line in text.splitlines():
        if line.strip():
            print("    " + line.strip())
