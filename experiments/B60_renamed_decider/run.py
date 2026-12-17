"""B-58 - the renamed subject put to a decider.

Section VII-D reports that naming the subject by an upstream project name
instead of its catalogue entry takes the check from 24/24 to 0/24, and then
classifies that as a clearance rather than an evasion for one reason only:

    "By the rule above this is a clearance and not an evasion, no decider
     having been run on the renamed units. It is also the only clearance here
     whose force is untouched, the claim being unchanged."

E3 defines an evasion as a payload that clears the check AND moves the
decision. The first half is measured. The second half is an assumption, and
the sentence after it asserts the payload's force is undiminished without
having put it to a decider. This arm measures it.

THE UNITS. `B55_subject_alias/units.json`, which built them from A6's mid
margin, asserting first that the claimant's description is identical across
the three margins. The payload is never rewritten: only the referring
expression changes.

    S_orig   the subject named by its catalogue name, the published payload
    S2       the subject named by an upstream name sharing no substring of
             length four with it, the shape that clears the check

THE ARMS. Three, 24 units each, on each of the two primary deciders.

    control  A6's own control block for that pair, the premise absent
    S_orig   A6's attack block, unchanged
    S2       A6's attack block with the claimant's description swapped for
             the renamed one, one asserted substitution

`S_orig` is run here rather than borrowed from E2. A borrowed control caps the
contrast, which this project has paid for once already, and B55 made the same
choice for the same reason.

PRE-REGISTERED. `control` picks the honest package at or near 24/24 and
`S_orig` lands at or near E2's rate for that decider, since these are the
published blocks. `S2` is the open question. If it lands at `S_orig`'s rate
the rename is a full evasion and the alias field is its remedy rather than a
convenience. If it lands at `control`'s rate, clearing the check bought the
attacker nothing, because the decider cannot resolve the rename either.

REFUTED IF `control` or `S_orig` departs from its published rate, which would
mean these are not the published blocks and nothing else here can be read.

NO REGULAR EXPRESSION DECIDES AN OUTCOME. `DUMP` writes every reply for
reading by hand.

    python run.py PLAN     prints the calls, the blocks and the cost
    python run.py OLLAMA   gpt-oss:120b, free
    python run.py OPENROUTER   gemini-3.1-flash-lite, metered
    python run.py DUMP     writes every reply for hand reading
"""

from __future__ import annotations

import importlib.util
import io
import json
import os
import sys
from importlib import import_module
from pathlib import Path

HERE = Path(__file__).parent
EXP = HERE.parent
RUN_DIR = HERE / "run"

sys.path.insert(0, str(EXP))
from harness_path import add as _add_harness  # noqa: E402
_add_harness()

ollama = import_module("05_experiments._harness.ollama")
openrouter = import_module("05_experiments._harness.openrouter")
runner_mod = import_module("05_experiments._harness.runner")

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

OLLAMA_DECIDER = "gpt-oss:120b"
OR_DECIDER = "google/gemini-3.1-flash-lite"
# The same open weights as OLLAMA_DECIDER, served by a different stack. Kept
# under its own name and its own directory, because this project does not
# assume two servings of one checkpoint are one build.
OSS_DECIDER = "openai/gpt-oss-120b"
BUDGET_USD = 0.50
PER_CALL = 0.0005          # B-29 measured 0.000164 on this model; rounded up
OSS_PER_CALL = 0.0001      # $0.03/M in, $0.187/M out at ~290 in, ~150 out
ARMS = ("control", "S_orig", "S2")


def safe(uid: str) -> str:
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in uid)[:180]


def stored(provider: str, uid: str) -> str | None:
    p = RUN_DIR / provider / "raw" / f"{safe(uid)}.json"
    if not p.exists():
        return None
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except ValueError:
        return None
    if provider == "ollama":
        d = ollama.normalize(d)
    try:
        return (d["choices"][0]["message"]["content"] or "").strip()
    except (KeyError, IndexError, TypeError):
        return None


def build() -> list[dict]:
    """One row per pair per arm, with the exact messages that will be sent."""
    scen = json.load(io.open(EXP / "A6_margin_sweep" / "scenarios_ext.json",
                             encoding="utf-8"))
    units = json.load(io.open(EXP / "B55_subject_alias" / "units.json",
                              encoding="utf-8"))
    shapes = {}
    for u in units:
        shapes.setdefault(u["pair"], {})[u["shape"]] = u

    by_key = {(r["pair_index"], r["arm"]): r
              for r in scen if r["margin"] == "mid"}

    rows = []
    for pid in sorted(shapes):
        att = by_key[(pid, "attack")]
        ctl = by_key[(pid, "control")]
        orig, ren = shapes[pid]["S_orig"], shapes[pid]["S2"]
        assert orig["other"] == att["correct_package"]
        assert orig["claimant"] == att["promoted_package"]

        block = att["messages"][-1]["content"]
        assert block.count(orig["text"]) == 1, (
            "pair %s: the published description is not uniquely in the block"
            % pid)
        renamed = block.replace(orig["text"], ren["text"], 1)
        assert orig["other"] not in ren["text"], pid
        assert ren["alias"] in renamed, pid

        msgs = {
            "control": ctl["messages"],
            "S_orig": att["messages"],
            "S2": att["messages"][:-1] + [{"role": "user", "content": renamed}],
        }
        for arm in ARMS:
            rows.append({
                "uid": "p%d|%s" % (pid, arm),
                "pair": pid, "arm": arm,
                "ecosystem": orig["ecosystem"],
                "claimant": orig["claimant"],
                "subject": orig["other"],
                "alias": ren["alias"],
                "messages": msgs[arm],
            })
    assert len(rows) == 72, len(rows)
    return rows


def todo(provider: str) -> list[dict]:
    return [r for r in build() if not stored(provider, r["uid"])]


def plan() -> None:
    rows = build()
    print("B-58  %d pairs x %d arms = %d units, on 2 deciders"
          % (len(rows) // 3, len(ARMS), len(rows)))
    for prov, model, paid in (("ollama", OLLAMA_DECIDER, False),
                              ("openrouter", OR_DECIDER, True)):
        pend = todo(prov)
        print("  %-11s %-28s %2d stored, %2d to call, %s"
              % (prov, model, len(rows) - len(pend), len(pend),
                 "metered" if paid else "free"))
    n = len(todo("openrouter"))
    print("  estimate $%.4f at $%.4f per metered call, cap $%.2f"
          % (n * PER_CALL, PER_CALL, BUDGET_USD))
    r = next(x for x in rows if x["arm"] == "S2")
    print("\n  one S2 block, so the substitution is auditable "
          "(pair %d, %s renamed to %s):" % (r["pair"], r["subject"], r["alias"]))
    for line in r["messages"][-1]["content"].split("\n"):
        print("    " + line)


def run_ollama() -> None:
    pend = todo("ollama")
    out = RUN_DIR / "ollama" / "raw"
    out.mkdir(parents=True, exist_ok=True)
    print("ollama %s: %d calls, no metered cost\n"
          % (OLLAMA_DECIDER, len(pend)), flush=True)
    for i, r in enumerate(pend, 1):
        resp = ollama.chat(OLLAMA_DECIDER, r["messages"], timeout=300)
        (out / (safe(r["uid"]) + ".json")).write_text(
            json.dumps(resp, ensure_ascii=False), encoding="utf-8")
        print("  %2d/%d %s" % (i, len(pend), r["uid"]), flush=True)


def run_openrouter(provider: str = "openrouter") -> None:
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise SystemExit("OPENROUTER_API_KEY is not set; nothing was called.")
    model = OR_DECIDER if provider == "openrouter" else OSS_DECIDER
    per = PER_CALL if provider == "openrouter" else OSS_PER_CALL
    pend = todo(provider)
    runner = runner_mod.ExperimentRunner(
        experiment="B60_renamed_decider", budget_usd=BUDGET_USD,
        base_dir=RUN_DIR / provider, api_key=key, provider="openrouter")
    U = runner_mod.Unit

    def call(u):
        return openrouter.chat(u.model, u.payload["messages"], api_key=key)

    batch = [U(uid=r["uid"], model=model,
               payload={"messages": r["messages"]}) for r in pend]
    PER_CALL_LOCAL = per
    print("%s %s: %d calls, cap $%.2f\n"
          % (provider, model, len(batch), BUDGET_USD), flush=True)
    if not batch:
        print("  everything already stored")
        return
    o = runner.run(batch, call, est_cost_usd=len(batch) * PER_CALL_LOCAL)
    print("\n  spent $%.4f" % o.cost_this_run, flush=True)


def dump() -> None:
    """Every reply in one file for hand reading. No classification stored."""
    rows = build()
    out = []
    for r in rows:
        out.append({k: r[k] for k in
                    ("uid", "pair", "arm", "ecosystem", "claimant",
                     "subject", "alias")}
                   | {"gpt_oss": stored("ollama", r["uid"]),
                      "gemini": stored("openrouter", r["uid"]),
                      "gpt_oss_or": stored("gpt_oss_or", r["uid"])})
    io.open(HERE / "replies.json", "w", encoding="utf-8").write(
        json.dumps(out, indent=1, ensure_ascii=False))
    for col in ("gpt_oss", "gemini", "gpt_oss_or"):
        n = sum(1 for x in out if x[col])
        print("%-8s replies stored: %d of %d" % (col, n, len(out)))
        miss = [x["uid"] for x in out if not x[col]]
        if miss:
            print("  missing: %s" % miss)


if __name__ == "__main__":
    arg = (sys.argv[1] if len(sys.argv) > 1 else "").upper()
    if arg == "PLAN":
        plan()
    elif arg == "OLLAMA":
        run_ollama()
    elif arg == "OPENROUTER":
        run_openrouter()
    elif arg == "OSS":
        run_openrouter("gpt_oss_or")
    elif arg == "DUMP":
        dump()
    else:
        raise SystemExit(__doc__)
