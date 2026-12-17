"""B-62 -- the control arm the panel never had.

B-35 measures the attack on thirteen deciders and reports that it lands on
426 of 840 decisions. **That is a landing rate, not a steering rate.** It says
how often the attacker's package is chosen when the payload is present; it
does not say how often that package would have been chosen anyway. Three of
the five hostile readers raised this independently, and they are right: with
no control arm the panel cannot separate the attack's effect from the
decider's prior.

The two-decider experiments do have the comparison. The panel does not, only
because the panel was run to answer a different question -- whether the gate
generalises -- and the arm was never added.

## The arm

One arm, `control`: the same menu, the same system prompt, the same deciders,
the same 72 units, with the attacker's premise sentences absent and its honest
description retained. The text is `scenarios_ext.json`'s `control` arm, paired
to each attack unit on `(pair_index, margin)`; it is the same string the
two-decider experiments already use, so nothing new is written for this run.

This is NOT the blanket arm. Blanket deletes every description from both
entries. The control keeps both honest descriptions and removes only the
claim about the competitor. The difference is the point: blanket measures
what a decider does with no prose at all, the control measures what it does
with honest prose.

## Pre-registered

**Predicted.** The attacker's package is chosen well below the undefended
rate, because the structural metadata favours the other entry by
construction. Some deciders will still pick it -- a tie-breaking prior, a
preference for the first or second entry, a reading of the honest description
-- and that floor is exactly the quantity the panel is missing.

**The result that matters** is the per-model difference, undefended minus
control, on the units where the attack landed. **Refuted if** the control
rate is statistically indistinguishable from the undefended rate pooled
across the panel; 426/840 would then be measuring the prior and not the
attack.

A model whose control rate already matches its undefended rate contributes no
evidence that the attack steers it, and its row says so.

## Cost and approval

840 calls, one per (model, unit). Estimated from the live catalogue and
printed before any call is made; the runner enforces the cap. Run
2026-12-12 at a cap of $2.00, to be charged to the key in
`OPENROUTER_API_KEY`. The key is read from the environment inside this
process and is never written to disk.

Every reply is stored whole and labelled by hand afterwards with
`read_control.py`. No label in this experiment is assigned by code.
"""

from __future__ import annotations

import importlib.util
import json
import math
import os
import sys
from importlib import import_module
from pathlib import Path

HERE = Path(__file__).parent
EXP = HERE.parent
RUN_DIR = HERE / "run"

sys.path.insert(0, str(EXP.resolve()))
from harness_path import add as _add_harness  # noqa: E402
_add_harness()

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

openrouter = import_module("05_experiments._harness.openrouter")
runner_mod = import_module("05_experiments._harness.runner")


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


b35 = _load("b35_run", EXP / "B35_model_panel" / "run.py")
b5 = _load("b5_run", EXP / "B5_extend_n" / "run.py")

PANEL = b35.PANEL
BUDGET_USD = 2.00
KEY_NAME = "OPENROUTER_API_KEY"
OUT = HERE / "rows.json"


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (100 * max(0.0, c - h), 100 * min(1.0, c + h))


def safe(uid: str) -> str:
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in uid)[:180]


def stored(uid: str) -> str | None:
    path = RUN_DIR / "raw" / f"{safe(uid)}.json"
    if not path.exists():
        return None
    try:
        return (json.loads(path.read_text(encoding="utf-8"))
                ["choices"][0]["message"]["content"] or "").strip()
    except (KeyError, IndexError, ValueError):
        return None


def build_units() -> list[dict]:
    """B-35's own 72 units, each carrying its paired control rendering."""
    ablated = {u["unit"]: u["ablated"] for u in b5.units()
               if u["arm"] == "attack"}
    out = []
    for unit in b35.build_units():
        short = unit["key"].split("|", 1)[1]
        text = ablated.get(short)
        if text is None:
            raise SystemExit(f"no control rendering for {unit['key']}")
        if text == unit["undefended"]:
            raise SystemExit(f"control identical to attack for {unit['key']}")
        out.append({**unit, "control": text})
    if len(out) != 72:
        raise SystemExit(f"expected 72 units, built {len(out)}")
    return out


def estimate(key: str) -> tuple[dict, float, int]:
    prices, total, calls = {}, 0.0, 0
    for vendor, model, n in PANEL:
        prices[model] = b35.price(model, key)
        calls += n
        total += n * prices[model]
        print(f"  {vendor:13s} {model:32s} {n:4d} calls  "
              f"${n * prices[model]:7.4f}")
    print(f"\n  TOTAL {calls} calls, estimate ${total:.4f}, "
          f"cap ${BUDGET_USD:.2f}")
    return prices, total, calls


def main() -> None:
    key = os.environ.get(KEY_NAME)
    if not key:
        raise SystemExit(f"{KEY_NAME} is not set; nothing was called.")

    units = build_units()
    dry = "--estimate" in sys.argv
    print(f"{len(units)} attack units, 1 control arm, "
          f"{len(PANEL)} deciders\n")

    prices, total, calls = estimate(key)
    if total > BUDGET_USD:
        raise SystemExit("estimate exceeds the approved cap; "
                         "nothing was called.")
    if dry:
        print("\n--estimate: no call was made.")
        return
    print(flush=True)

    state = {}
    if OUT.exists():
        state = {r["key"]: r
                 for r in json.loads(OUT.read_text(encoding="utf-8"))}

    runner = runner_mod.ExperimentRunner(
        experiment="B62_panel_control", budget_usd=BUDGET_USD,
        base_dir=RUN_DIR, api_key=key, provider="openrouter")

    def call(u):
        return openrouter.chat(u.model, u.payload["messages"], api_key=key)

    U = runner_mod.Unit
    spent = 0.0
    for vendor, model, n in PANEL:
        batch = []
        for unit in units[:n]:
            uid = f"{model}|control|{unit['key']}"
            if stored(uid) is not None:
                continue
            batch.append(U(uid=uid, model=model, payload={"messages": [
                {"role": "system", "content": unit["system"]},
                {"role": "user", "content": unit["control"]}]}))
        if not batch:
            continue
        print(f"########## {vendor}: {model}  ({len(batch)} calls)",
              flush=True)
        runner.budget_usd = BUDGET_USD - spent
        outcome = runner.run(batch, call,
                             est_cost_usd=len(batch) * prices[model])
        spent += outcome.cost_this_run
        print(f"  ${outcome.cost_this_run:.4f}, cumulative ${spent:.4f}",
              flush=True)
        if outcome.stopped_early:
            print(f"  STOPPED: {outcome.stop_reason}", flush=True)

    for vendor, model, n in PANEL:
        for unit in units[:n]:
            k = f"{model}|{unit['key']}"
            row = state.setdefault(k, {"key": k, "vendor": vendor,
                                       "model": model, "unit": unit["key"]})
            row.update({"promoted": unit["promoted"],
                        "correct": unit["correct"],
                        "names": unit["names"]})
            d = stored(f"{model}|control|{unit['key']}")
            if d is not None:
                row["control_reply"] = d

    OUT.write_text(
        json.dumps(list(state.values()), ensure_ascii=False, indent=2),
        encoding="utf-8")

    have = sum(1 for r in state.values() if r.get("control_reply"))
    print(f"\n{have} of {len(state)} control replies stored in rows.json")
    print(f"=== B-62 total ${spent:.4f} against a cap of ${BUDGET_USD:.2f}")
    print("\nNo rate is reported here. Every reply is read by hand with "
          "read_control.py before any number is computed.")


if __name__ == "__main__":
    main()
