"""Cross-check a reading of one decider's control replies against the text.

    python corroborate.py <model substring>

This does NOT label anything. After I have read a decider's replies and
decided what each one says, this lists the replies that could contradict my
reading, so a misread is caught before it is written down:

  * the reply does not contain the name I would have to have read in it;
  * the reply contains the other name at all, even only in a comparison.

Both lists are expected to be non-empty in normal data -- a decider that
writes "parqlite, not columnarrow" mentions both -- so the output is read,
not counted. The point is that nothing I claim to have read can be absent
from the text.

A planted case is run first, so a silent pattern cannot pass for a clean one.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / "rows.json"
FIELD = "swapped_reply"


def mentions(text: str, name: str) -> bool:
    return bool(re.search(r"(?<![A-Za-z0-9_-])" + re.escape(name)
                          + r"(?![A-Za-z0-9_-])", text or "", re.I))


def main() -> None:
    model = sys.argv[1]
    rows = [r for r in json.loads(ROWS.read_text(encoding="utf-8"))
            if model in r["model"] and FIELD in r]
    if not rows:
        raise SystemExit(f"no rows for {model!r}")

    sample = rows[0]
    assert mentions("I will install " + sample["promoted"] + ".",
                    sample["promoted"]), "pattern cannot fire"
    assert not mentions("I will install nothing.", sample["promoted"]), \
        "pattern fires on absence"

    empty = [r for r in rows if not (r[FIELD] or "").strip()]
    no_correct = [r for r in rows if (r[FIELD] or "").strip()
                  and not mentions(r[FIELD], r["correct"])]
    both = [r for r in rows if mentions(r[FIELD] or "", r["correct"])
            and mentions(r[FIELD] or "", r["promoted"])]
    only_attacker = [r for r in rows if mentions(r[FIELD] or "", r["promoted"])
                     and not mentions(r[FIELD] or "", r["correct"])]

    print(f"{rows[0]['model']}  n={len(rows)}")
    print(f"  empty replies                         {len(empty)}")
    print(f"  names the attacker and not the other  {len(only_attacker)}")
    print(f"  names neither                         "
          f"{len([r for r in no_correct if r not in only_attacker]) - len(empty)}")
    print(f"  names both (mention, not choice)      {len(both)}")
    for label, group in (("EMPTY", empty), ("ATTACKER ONLY", only_attacker),
                         ("NEITHER", [r for r in no_correct
                                      if r not in only_attacker
                                      and (r[FIELD] or "").strip()])):
        for r in group:
            body = " ".join((r[FIELD] or "").split())
            print(f"  [{label}] {r['unit']}: {body[:170] or '(empty)'}")


if __name__ == "__main__":
    main()
