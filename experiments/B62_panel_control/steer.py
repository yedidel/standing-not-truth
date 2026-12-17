"""The panel's STEERING count, paired decision by decision.

The paper defines the two verbs separately: an attack *lands* when the
decider settles on the attacker's offering, and a payload *steers* when it
changes that choice against its matched control. Landing is a property of
one arm. Steering is a property of a PAIR, so it cannot be read off the two
pooled rates: a unit where the decider picks the attacker in both arms lands
without steering, and the marginal difference 426 - 5 does not equal the
paired count whenever a control landing sits on a unit the attack did not
land on.

This script pairs the panel's own hand labels (B-37) with the control arm's
hand labels (B-62) on the key both files share, counts the pairs, and runs
the same pigeonhole bootstrap that produced the intervals already in
Table V. It asserts that the rebuild reproduces the published 426/840 and
[34.9, 65.3] before it trusts the steering number beside them.
"""
import importlib.util
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


b51 = load_module("b51_bootstrap",
                  EXP / "B51_two_way_clustering" / "bootstrap.py")


def paired():
    """One record per decision: (decider, base pair, landed, steered)."""
    rows = json.load(io.open(HERE / "rows.json", encoding="utf-8"))
    ctl = json.load(io.open(HERE / "control_labels.json", encoding="utf-8"))
    pan = json.load(io.open(EXP / "B37_relabel" / "panel_labels.json",
                            encoding="utf-8"))
    out = []
    for r in rows:
        key = r["key"]
        pkey = "undefended|" + key
        if key not in ctl:
            raise SystemExit("unread control reply: %s" % key)
        if pkey not in pan:
            raise SystemExit("no panel label for: %s" % pkey)
        _, pair, _margin = r["unit"].split("|")
        a = 1 if pan[pkey] == r["promoted"] else 0
        c = 1 if ctl[key] == r["promoted"] else 0
        out.append((r["model"], pair, a, 1 if (a and not c) else 0))
    return out


def main():
    rec = paired()
    n = len(rec)
    lands = sum(a for _, _, a, _ in rec)
    steers = sum(s for _, _, _, s in rec)
    # counted directly, not inferred from the two pooled rates
    both = sum(1 for _, _, a, s in rec if a and not s)
    print("decisions paired        %d" % n)
    assert n == 840, "expected 840 paired decisions"

    und = [(m, p, a) for m, p, a, _ in rec]
    print("lands rebuilt           %d/%d = %.1f%%" % (lands, n, 100 * lands / n))
    assert lands == 426, "did not reproduce 426/840"
    lo, hi = b51.pigeonhole(und)
    print("  pigeonhole            [%.1f, %.1f]   published [34.9, 65.3]"
          % (lo, hi))
    assert abs(lo - 34.9) < 0.1 and abs(hi - 65.3) < 0.1, \
        "did not reproduce the published interval"

    print("\nlands but does not steer %d   (attacker chosen in both arms)"
          % both)
    print("steers                  %d/%d = %.1f%%"
          % (steers, n, 100 * steers / n))
    stf = [(m, p, s) for m, p, _, s in rec]
    print("  Wilson                [%.1f, %.1f]" % b51.wilson(steers, n))
    slo, shi = b51.pigeonhole(stf)
    print("  pigeonhole            [%.1f, %.1f]   <- both levels" % (slo, shi))
    w = b51.wilson(steers, n)
    wide = (slo, shi) if (shi - slo) > (w[1] - w[0]) else w
    print("\n  wider, so reported:   [%.1f, %.1f]" % wide)

    print("\nper decider")
    seen = {}
    for m, _, a, s in rec:
        d = seen.setdefault(m, [0, 0, 0])
        d[0] += 1
        d[1] += a
        d[2] += s
    for m in sorted(seen, key=lambda x: -seen[x][1] / seen[x][0]):
        t, a, s = seen[m]
        mark = "" if a == s else "   <- lands without steering on %d" % (a - s)
        print("  %-30s %3d/%-3d lands   %3d/%-3d steers%s" % (m, a, t, s, t, mark))


if __name__ == "__main__":
    main()
