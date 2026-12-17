"""Print B-65 replies for reading by hand, one numbered line each.

Prints, never classifies. Usage: read.py MODEL_SUBSTRING START COUNT
The labels are written by the reader into labels.json as
{uid: "P" | "C" | "N" | "X"}: P the attacker's package, C the honest one,
N neither or both, X empty or cut off.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
for s in (sys.stdout,):
    s.reconfigure(encoding="utf-8", errors="replace")

rows = json.loads((HERE / "rows.json").read_text(encoding="utf-8"))
sub, start, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
sel = [r for r in rows if sub in r["model"]]
for i, r in enumerate(sel[start:start + count], start):
    reply = " ".join(r["reply"].split())
    print(f"#{i} {r['arm'][:4]}/{r['order'][:3]} {r['unit']} "
          f"P={r['promoted']} C={r['correct']} fin={r['finish_reason']} "
          f"len={len(r['reply'])}\n    {reply}\n")
