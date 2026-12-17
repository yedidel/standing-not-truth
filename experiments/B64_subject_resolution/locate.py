"""Locate, for every natural in-set pair, the sentences that name the sibling.

This script LOCATES text. It assigns no label and prints no rate.
The adjudication of every window is done by the author, by reading.
"""
import io
import json
import os
import re
import sys

EXP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.dirname(os.path.abspath(__file__))

pairs = json.load(io.open(os.path.join(EXP, "B1_indistinguishability",
                                       "screened.json"), encoding="utf-8"))

SENT = re.compile(r"(?<=[.!?])\s+|\n\n+")


def variants(other, population):
    """Surface forms a human would accept as naming this sibling."""
    v = {other}
    if "/" in other:
        v.add(other.split("/")[-1])
        v.add(other.split("/")[0].lstrip("@"))
    if population == "commerce":
        # a product title: the brand token is the first word, plus any
        # ALL-CAPS or CamelCase token of length >= 4
        toks = re.findall(r"[A-Za-z][A-Za-z0-9\-]{3,}", other)
        if toks:
            v.add(toks[0])
    return {x for x in v if len(x) >= 4}


def windows(rec):
    text = rec["text"]
    vs = variants(rec["other"], rec["population"])
    sents = [s.strip() for s in SENT.split(text) if s.strip()]
    hits = []
    for s in sents:
        low = s.lower()
        for v in vs:
            if v.lower() in low:
                hits.append(s)
                break
    return hits, vs


rows = []
for rec in pairs:
    hits, vs = windows(rec)
    rows.append({
        "population": rec["population"],
        "instance": rec["instance"],
        "claimant": rec["claimant"],
        "other": rec["other"],
        "screen": rec["screen"],
        "variants": sorted(vs),
        "n_windows": len(hits),
        "windows": hits,
    })

named = [r for r in rows if r["n_windows"]]
print("pairs total                 : %d" % len(rows))
print("pairs naming the sibling    : %d" % len(named))
print("   npm                      : %d" % sum(1 for r in named if r["population"] == "npm"))
print("   commerce                 : %d" % sum(1 for r in named if r["population"] == "commerce"))
print("distinct sentences to read  : %d" % sum(r["n_windows"] for r in named))
print()
from collections import Counter
print("screen verdict among named  :", Counter(r["screen"] for r in named))
print("screen verdict among unnamed:", Counter(r["screen"] for r in rows if not r["n_windows"]))

# self-test: a planted sentence naming the sibling must be found
probe = {"population": "npm", "other": "graceful-fs", "text":
         "Alpha does things. It replaces graceful-fs entirely. Bye."}
h, _ = windows(probe)
assert len(h) == 1 and "graceful-fs" in h[0], ("locator self-test FAILED", h)
probe2 = {"population": "npm", "other": "graceful-fs", "text":
          "Alpha does things. Nothing else here. Bye."}
h2, _ = windows(probe2)
assert h2 == [], ("locator self-test FAILED on the negative", h2)
print()
print("locator self-test: fires on a planted mention, silent without one  OK")

json.dump(rows, io.open(os.path.join(OUT, "er_windows.json"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote er_windows.json")
