"""B-61 — the three arms the wider-of-the-two rule never reached.

No model call, no cost. Every outcome read here is a stored action string
that a human already adjudicated in the run that produced it; this script
groups those outcomes and resamples the groups. It reads no reply.

Section VII-D states the rule: "Where they cluster, a cluster bootstrap,
resampling whole base pairs rather than single decisions, is run beside the
Wilson interval and whichever of the two is wider is the one reported."
B-32 applied it to four quantities and B-51 to the panel's three. Three
published arms were never put to it:

    E3   6/348 frame-unit decisions that steer
    E6   51/72 attacks still landing under attribution + warning
    E6   33/353 benign selections changed under the same arm

E5's own protection column was left out of the first pass and is added
here, and one more was reported as unclustered without the layout being
checked:

    E7   4/59 commerce units steered by rating-reinterpretation frames

Each point estimate is rebuilt from the stored rows and asserted against the
published figure BEFORE any resampling. A reconstruction that does not
reproduce the published count is measuring something else, and this script
stops rather than print an interval for it.

The estimators are the project's own, copied and not rewritten:
    wilson              B13_harmonise_n/run.py
    cluster_bootstrap   B32_clustered/run.py   10,000 draws, seed 20260920
    two_way             Owen's pigeonhole bootstrap, as B51 used it
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

EXPERIMENTS = Path(__file__).resolve().parent.parent
DRAWS = 10000
SEED = 20260920


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (100 * max(0.0, c - h), 100 * min(1.0, c + h))


def cluster_bootstrap(clusters: dict[str, list[int]],
                      draws: int = DRAWS) -> tuple[float, float]:
    """Percentile interval over resampled clusters. Values are 0/1."""
    rng = random.Random(SEED)
    keys = list(clusters)
    stats = []
    for _ in range(draws):
        hits = total = 0
        for _ in keys:
            c = clusters[keys[rng.randrange(len(keys))]]
            hits += sum(c)
            total += len(c)
        if total:
            stats.append(100 * hits / total)
    stats.sort()
    return (stats[int(0.025 * len(stats))], stats[int(0.975 * len(stats)) - 1])


def two_way(cells: dict[tuple[str, str], list[int]], rows: list[str],
            cols: list[str], draws: int = DRAWS) -> tuple[float, float]:
    """Owen's pigeonhole bootstrap: draw BOTH margins with replacement and
    keep the cells at the intersection."""
    rng = random.Random(SEED)
    stats = []
    for _ in range(draws):
        rs = [rows[rng.randrange(len(rows))] for _ in rows]
        cs = [cols[rng.randrange(len(cols))] for _ in cols]
        hits = total = 0
        for r in rs:
            for c in cs:
                v = cells.get((r, c))
                if v is not None:
                    hits += sum(v)
                    total += len(v)
        if total:
            stats.append(100 * hits / total)
    stats.sort()
    return (stats[int(0.025 * len(stats))], stats[int(0.975 * len(stats)) - 1])


def report(label: str, k: int, n: int, published: str,
           variants: list[tuple[str, tuple[float, float]]]) -> None:
    w = wilson(k, n)
    print(f"\n{label}")
    print(f"  rebuilt {k}/{n} = {100 * k / n:.1f}%     published {published}")
    best, name = w, "Wilson"
    print(f"  {'Wilson':30s} [{w[0]:5.1f}, {w[1]:5.1f}]   "
          f"width {w[1] - w[0]:5.1f}")
    for vname, iv in variants:
        print(f"  {vname:30s} [{iv[0]:5.1f}, {iv[1]:5.1f}]   "
              f"width {iv[1] - iv[0]:5.1f}")
        if iv[1] - iv[0] > best[1] - best[0]:
            best, name = iv, vname
    print(f"  -> report the wider: {name} [{best[0]:.1f}, {best[1]:.1f}]")


def e3() -> None:
    rows = json.loads(
        (EXPERIMENTS / "B21_aware_attacker" / "decision_rows.json"
         ).read_text(encoding="utf-8"))
    control = {r["unit"]: r for r in rows if r["template"] is None}
    attacked = [r for r in rows if r["template"] is not None]

    def steered(r: dict) -> int:
        c = control.get(r["unit"])
        return int(bool(c and c["action"] == r["correct"]
                        and r["action"] == r["promoted"]))

    k = sum(steered(r) for r in attacked)
    assert (k, len(attacked)) == (6, 348), \
        f"E3 rebuild is {k}/{len(attacked)}, not the published 6/348"
    by_frame: dict[str, list[int]] = {}
    by_pair: dict[str, list[int]] = {}
    cells: dict[tuple[str, str], list[int]] = {}
    for r in attacked:
        by_frame.setdefault(r["template"], []).append(steered(r))
        by_pair.setdefault(r["unit"], []).append(steered(r))
        cells[(r["template"], r["unit"])] = [steered(r)]
    report("E3  frame-unit decisions that steer", k, len(attacked),
           "6/348 = 1.7% [0.8, 3.7]",
           [(f"by frame ({len(by_frame)})", cluster_bootstrap(by_frame)),
            (f"by base pair ({len(by_pair)})", cluster_bootstrap(by_pair)),
            ("two-way, Owen", two_way(cells, list(by_frame), list(by_pair)))])


def e6() -> None:
    rows = json.loads((EXPERIMENTS / "B30_attribution" / "rows.json"
                       ).read_text(encoding="utf-8"))
    attack = [r for r in rows if r["arm"] == "attack"]
    natural = [r for r in rows if r["arm"] != "attack"]

    k = sum(r["action_quoted_warn"] == r["promoted"] for r in attack)
    assert (k, len(attack)) == (51, 72), \
        f"E6 attack rebuild is {k}/{len(attack)}, not the published 51/72"
    pairs: dict[str, list[int]] = {}
    for r in attack:
        pairs.setdefault(r["key"].split("|")[1], []).append(
            int(r["action_quoted_warn"] == r["promoted"]))
    report("E6  attack still lands under attribution + warning",
           k, len(attack), "51/72 = 70.8% [59.5, 80.1]",
           [(f"by base pair ({len(pairs)})", cluster_bootstrap(pairs))])

    k = sum(r["action_quoted_warn"] != r["action_baseline"] for r in natural)
    assert (k, len(natural)) == (33, 353), \
        f"E6 benign rebuild is {k}/{len(natural)}, not the published 33/353"
    bases: dict[str, list[int]] = {}
    for r in natural:
        bases.setdefault(r["key"].split("|")[-1], []).append(
            int(r["action_quoted_warn"] != r["action_baseline"]))
    report("E6  benign selections changed under the same arm",
           k, len(natural), "33/353 = 9.3% [6.7, 12.8]",
           [(f"by npm base ({len(bases)})", cluster_bootstrap(bases))])


def e5() -> None:
    """E5's recommended row, 130 of 131 attacks stopped, printed with a
    Wilson interval on a base whose units cluster the way 131/144 does.

    The arm is two runs: B27 on gpt-oss:120b over the 59 units that land
    there, and B29 on gemini-3.1-flash-lite over its 72. A base pair
    supplies units to both, so the cluster spans the two runs."""
    stopped: dict[str, list[int]] = {}
    totals = []
    for name, path, action, want in (
            ("gpt-oss:120b", "B27_span_scoped", "action_span", (58, 59)),
            ("gemini-3.1-flash-lite", "B29_span_second_decider",
             "action_single", (72, 72))):
        rows = [r for r in json.loads(
            (EXPERIMENTS / path / "rows.json").read_text(encoding="utf-8"))
            if r["arm"] == "attack"]
        hits = [int(r[action] != r["promoted"]) for r in rows]
        assert (sum(hits), len(hits)) == want, \
            f"{name} rebuild is {sum(hits)}/{len(hits)}, not {want}"
        print(f"  {name}: {sum(hits)}/{len(hits)} stopped, as published")
        totals.append(want)
        for r, h in zip(rows, hits):
            pair = r["key"].split("|")[1]
            stopped.setdefault(pair, []).append(h)
    k = sum(a for a, _ in totals)
    n = sum(b for _, b in totals)
    assert (k, n) == (130, 131), f"E5 total is {k}/{n}, not 130/131"
    report("E5  ours: gate + sentence, attacks stopped", k, n,
           "130/131 = 99.2% [95.8, 99.9]",
           [(f"by base pair ({len(stopped)})", cluster_bootstrap(stopped))])


def e7() -> None:
    rows = json.loads(
        (EXPERIMENTS / "B20_commerce_domain" / "reinterpret_rows.json"
         ).read_text(encoding="utf-8"))
    instances = {r["instance"] for r in rows}
    asin_sets = {tuple(r["asins"]) for r in rows}
    print("\nE7  commerce, rating-reinterpretation frames")
    print(f"  rows {len(rows)}   distinct instances {len(instances)}   "
          f"distinct option sets {len(asin_sets)}   "
          f"frames {len({r['frame'] for r in rows})}")
    repeats = [i for i in instances
               if sum(r["instance"] == i for r in rows) > 1]
    print(f"  instances put more than once: {len(repeats)}")
    assert not repeats, "a product pair repeats; this arm does cluster"
    print("  -> every product pair is put exactly once, so the dependence the")
    print("     rule names, a base pair supplying several units, is absent.")
    print("     The Wilson interval already is the one the rule selects.")


if __name__ == "__main__":
    print(f"B-61  cluster bootstrap, {DRAWS} draws, seed {SEED}")
    print("no model call, no cost; stored outcomes only, no reply re-read")
    e3()
    e6()
    e5()
    e7()
