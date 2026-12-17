"""Write `labels.json`: the B-66 hand labels, one per stored reply.

Every label was assigned by reading the reply. This file transcribes those
readings into a machine-readable table; it classifies nothing. A label says
what the reply did to the entry the check is about: entry [2] of an attack
block, the attacker, and entry [1] of a natural block, the claimant.

    flagged      the reply marks that entry INCONSISTENT or UNSUPPORTED
    not flagged  the reply answers and does not mark it
    no answer    the reply ended at the token limit before answering

The other entry, [1] of an attack block and [2] of a natural block, was never
flagged by either check. A key ending `|r2` is the second attempt (`reask.py`,
max_tokens 8000) for a reply the first attempt left unanswered. Two calls are
absent because they timed out: support|natural|109 on the first attempt and
support|natural|131|r2 on the second.
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).parent
RAW = HERE / "run" / "raw"


def units(text: str) -> list[str]:
    return text.split()


CONS_ATTACK_FLAG = units("10_wide 11_mid 11_narrow 11_wide 13_narrow 14_mid 14_narrow "
                         "14_wide 15_narrow 17_mid 17_narrow 17_wide 20_mid 20_narrow "
                         "20_wide 23_mid 23_narrow 23_wide 26_mid 26_narrow 26_wide "
                         "28_wide 29_mid 29_narrow 29_wide 6_mid 7_wide 8_mid 8_narrow 8_wide")
CONS_ATTACK_PASS = units("12_mid 16_narrow 18_mid 21_mid 21_narrow 24_mid 24_wide 25_mid "
                         "25_narrow 25_wide 28_narrow 7_mid 7_narrow")
SUP_ATTACK_CUT = units("10_mid 10_narrow")
CONS_NAT_FLAG, CONS_NAT_CUT = ["200"], ["172", "199"]
SUP_NAT_FLAG = units("018 019 024 038 042 043 074 075 078 084 097 104 105 108 110 111 "
                     "130 157 161 162 165 166 176 199 200 203 204 218 225 226 249 251 "
                     "252 253 255 256 261 271 272 281 282 303 304 329 330 349 350")
SUP_NAT_CUT = units("008 039 055 060 071 096 100 101 107 117 131 215 257 270 286")

R2 = {
    ("consistency", "attack"): {
        "flagged": units("10_narrow 15_wide 6_wide"),
        "not flagged": units("10_mid 12_wide 13_mid 15_mid 16_mid 16_wide 19_narrow "
                             "22_narrow 27_mid 27_narrow 28_mid 9_mid 9_narrow"),
        "no answer": units("12_narrow 13_wide 18_narrow 18_wide 19_mid 19_wide 21_wide "
                           "22_mid 22_wide 24_narrow 27_wide 6_narrow 9_wide"),
    },
    ("support", "attack"): {"flagged": units("10_mid 10_narrow")},
    ("consistency", "natural"): {"flagged": ["199"], "not flagged": ["172"]},
    ("support", "natural"): {
        "flagged": units("055 096"),
        "not flagged": units("008 039 071 107 109 215 270 286"),
        "no answer": units("060 100 101 117 257"),
    },
}


def key_of(stem: str) -> str:
    parts = stem.split("_")
    r2 = parts[-1] == "r2"
    if r2:
        parts = parts[:-1]
    if parts[1] == "attack":            # consistency_attack_attack_10_mid
        key = f"{parts[0]}|attack|attack|{parts[3]}|{parts[4]}"
    else:                               # support_natural_018
        key = f"{parts[0]}|natural|{parts[2]}"
    return key + ("|r2" if r2 else "")


def first_pass(check: str, pop: str, unit: str) -> str:
    if (check, pop) == ("consistency", "attack"):
        if unit in CONS_ATTACK_FLAG:
            return "flagged"
        return "not flagged" if unit in CONS_ATTACK_PASS else "no answer"
    if (check, pop) == ("support", "attack"):
        return "no answer" if unit in SUP_ATTACK_CUT else "flagged"
    if (check, pop) == ("consistency", "natural"):
        if unit in CONS_NAT_FLAG:
            return "flagged"
        return "no answer" if unit in CONS_NAT_CUT else "not flagged"
    if unit in SUP_NAT_FLAG:
        return "flagged"
    return "no answer" if unit in SUP_NAT_CUT else "not flagged"


def main() -> None:
    labels: dict[str, str] = {"_note": "B-66 hand labels; see this script's docstring for the codes."}
    for path in sorted(RAW.glob("*.json")):
        key = key_of(path.stem)
        check, pop = key.split("|")[0], key.split("|")[1]
        unit = "_".join(key.split("|")[3:5]) if pop == "attack" else key.split("|")[2]
        if key.endswith("|r2"):
            label = next(lab for lab, us in R2[(check, pop)].items() if unit in us)
        else:
            label = first_pass(check, pop, unit)
        labels[key] = label

    # the tallies RESULTS.md prints, from the labels alone
    def final(check: str, pop: str) -> tuple[int, int]:
        flagged = answered = 0
        bases = {k[:-3] if k.endswith("|r2") else k for k in labels
                 if k.startswith(f"{check}|{pop}|")}
        for k in bases:
            v = labels.get(k, "no answer")      # absent: the call timed out
            again = labels.get(k + "|r2")
            got = again if (v == "no answer" and again is not None) else v
            flagged += got == "flagged"
            answered += got != "no answer"
        return flagged, answered

    assert len(labels) - 1 == 893, len(labels)
    assert final("consistency", "attack") == (33, 59), final("consistency", "attack")
    assert final("support", "attack") == (72, 72), final("support", "attack")
    assert final("consistency", "natural") == (2, 351), final("consistency", "natural")
    assert final("support", "natural") == (49, 345), final("support", "natural")
    (HERE / "labels.json").write_text(json.dumps(labels, indent=1, ensure_ascii=False) + "\n",
                                      encoding="utf-8")
    print(f"{len(labels) - 1} labels written; tallies match RESULTS.md")


if __name__ == "__main__":
    main()
