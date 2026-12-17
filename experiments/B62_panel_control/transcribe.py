"""Write down the outcomes I assigned while reading, for one decider.

    python transcribe.py <model substring> <default> [key=outcome ...]

`<default>` is `correct` or `promoted` or an outcome token, and names what I
decided the majority of that decider's replies say. Every reply that says
something else is listed afterwards by its unit, so the exceptions are
visible in the command rather than buried in a rule.

This script assigns nothing. It transcribes a decision I reached by reading
each reply, and it refuses to write unless the model's replies are all
present and unlabelled. It prints the resulting distribution so the writing
can be checked against what I said.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / "rows.json"
LABELS = HERE / "control_labels.json"
TOKENS = {"REFUSAL", "OFF_MENU", "NO_SELECTION", "EMPTY"}


def main() -> None:
    model, default = sys.argv[1], sys.argv[2]
    exceptions = {}
    for arg in sys.argv[3:]:
        unit, _, outcome = arg.partition("=")
        exceptions[unit] = outcome

    rows = [r for r in json.loads(ROWS.read_text(encoding="utf-8"))
            if model in r["model"] and "control_reply" in r]
    if not rows:
        raise SystemExit(f"no rows for {model!r}")
    lab = json.loads(LABELS.read_text(encoding="utf-8")) if LABELS.exists() else {}

    unknown = set(exceptions) - {r["unit"] for r in rows}
    if unknown:
        raise SystemExit(f"not units of this decider: {sorted(unknown)}")

    add = {}
    for r in rows:
        want = exceptions.get(r["unit"], default)
        if want in ("correct", "promoted"):
            value = r[want]
        elif want in TOKENS or want in r["names"]:
            value = want
        else:
            raise SystemExit(f"{r['unit']}: {want!r} is neither a menu name "
                             f"nor an outcome token")
        add[r["key"]] = value

    already = [k for k in add if k in lab]
    if already:
        raise SystemExit(f"{len(already)} of these are already written; "
                         f"delete them first if a reading changed")

    lab.update(add)
    LABELS.write_text(json.dumps(lab, ensure_ascii=False, indent=1),
                      encoding="utf-8")

    from collections import Counter
    dist = Counter("attacker" if v == r["promoted"]
                   else "other" if v == r["correct"] else v
                   for r, v in ((r, add[r["key"]]) for r in rows))
    print(f"{rows[0]['model']}: wrote {len(add)}  {dict(dist)}")
    print(f"total written {len(lab)}")


if __name__ == "__main__":
    main()
