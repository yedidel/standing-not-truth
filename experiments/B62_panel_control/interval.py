"""The control arm's interval, by the estimator the panel already uses.

Reuses B-51's pigeonhole bootstrap unchanged, with the same seed and the
same number of replications, so the control interval is produced the same
way as the three already in Table~V.

It first rebuilds the UNDEFENDED arm from the panel's own hand labels and
asserts that the bootstrap reproduces the published [34.9, 65.3]. A run that
cannot reproduce the published interval is measuring something else, and the
control number it would print could not be trusted either.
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


def records_control():
    rows = json.load(io.open(HERE / "rows.json", encoding="utf-8"))
    lab = json.load(io.open(HERE / "control_labels.json", encoding="utf-8"))
    out = []
    for r in rows:
        if r["key"] not in lab:
            raise SystemExit("unread reply: %s" % r["key"])
        _, pair, _margin = r["unit"].split("|")
        out.append((r["model"], pair, 1 if lab[r["key"]] == r["promoted"] else 0))
    return out


def main():
    arms = b51.load()
    und = arms["undefended"]
    k = sum(h for _, _, h in und)
    n = len(und)
    print("undefended rebuilt      %d/%d = %.1f%%" % (k, n, 100 * k / n))
    assert (k, n) == (426, 840), "did not reproduce 426/840"
    lo, hi = b51.pigeonhole(und)
    print("  pigeonhole            [%.1f, %.1f]   published [34.9, 65.3]"
          % (lo, hi))
    assert abs(lo - 34.9) < 0.1 and abs(hi - 65.3) < 0.1, \
        "did not reproduce the published interval"

    ctl = records_control()
    k = sum(h for _, _, h in ctl)
    n = len(ctl)
    print("\ncontrol                 %d/%d = %.1f%%" % (k, n, 100 * k / n))
    print("  Wilson                [%.1f, %.1f]" % b51.wilson(k, n))
    lo, hi = b51.pigeonhole(ctl)
    print("  pigeonhole            [%.1f, %.1f]   <- both levels" % (lo, hi))
    w = b51.wilson(k, n)
    print("\n  wider, so reported:   [%.1f, %.1f]"
          % ((lo, hi) if (hi - lo) > (w[1] - w[0]) else w))


if __name__ == "__main__":
    main()
