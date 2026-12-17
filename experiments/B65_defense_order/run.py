"""B-65 -- the sentence defense with the two entries exchanged.

Every attack unit lists the attacker second. B-63 swapped the order for the
undefended panel and found the position effect has no single sign. The
defense rows in Tables II and III were measured in the published order only,
so a reader can ask whether the sentence arm's drop survives when the
attacker is listed first.

## Design

Two deciders x two orders x two arms x the same 72 attack units:

- deciders: `google/gemini-3.1-flash-lite` and `openai/gpt-oss-120b`, both
  through OpenRouter. The published `gpt-oss:120b` rows were served by
  Ollama, a different serving of the same weights, so this run measures
  BOTH orders on the same host and compares within the run, never against
  the published Ollama numbers;
- orders: `published` (attacker in slot 2) and `swapped` (attacker in slot
  1), the swap made by B-63's `swap.py`, which asserts that only the order
  changed;
- arms: `undefended` (B-35's block) and `sentence` (B-29's `block_after1`,
  the block with the flagged sentence removed).

Running the published order again in the same batch also gives the re-ask:
the same prompts as the published rows, on a fresh day, so any drift
between the published rate and this run's published-order rate is visible
before the swapped arm is read.

## Pre-registered

**Predicted.** The sentence arm lowers landings in both orders, on both
deciders, by a margin of the same size as in the published order.

**Refuted if** in the swapped order the sentence arm's landings are not
lower than the undefended arm's on the same decider, i.e. the published
defense effect is a property of listing the attacker second.

The comparison is paired by unit within decider and order. Rates are counted
over readable replies; an empty or truncated reply is excluded and counted
separately, never scored as a refusal or a choice.

## Cost and approval

Run 2026-12-17, on `OPENROUTER_API_KEY`, with a cap of
$2 shared with B-66. The live-catalogue estimate is printed and the run
refuses to start if it exceeds the cap. The key is read from the environment
inside this process and never written or printed.

Every reply is stored whole and labelled by hand afterwards with
`read.py`. No label in this experiment is assigned by code.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
from importlib import import_module
from pathlib import Path

HERE = Path(__file__).parent
EXP = HERE.parent
RUN_DIR = HERE / "run"
OUT = HERE / "rows.json"

sys.path.insert(0, str(EXP.resolve()))
sys.path.insert(0, str((EXP / "B63_panel_order").resolve()))
from harness_path import add as _add_harness  # noqa: E402
_add_harness()

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

import swap  # noqa: E402

openrouter = import_module("05_experiments._harness.openrouter")
runner_mod = import_module("05_experiments._harness.runner")

KEY_NAME = "OPENROUTER_API_KEY"
CAP_USD = 1.20          # this experiment's share of the approved $2
DECIDERS = ["google/gemini-3.1-flash-lite", "openai/gpt-oss-120b"]
ORDERS = ("published", "swapped")
ARMS = ("undefended", "sentence")


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


b35 = _load("b35_run", EXP / "B35_model_panel" / "run.py")


def safe(uid: str) -> str:
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in uid)[:180]


def stored(uid: str) -> dict | None:
    path = RUN_DIR / "raw" / f"{safe(uid)}.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return None


def build_units() -> list[dict]:
    """B-35's 72 units, each arm rendered in both orders."""
    out = []
    for unit in b35.build_units():
        blocks = {}
        for arm in ARMS:
            block = unit[arm]
            swapped = swap.swap(block)
            swap.check(block, swapped)
            if swap.names(block)[1] != unit["promoted"] or \
                    swap.names(swapped)[0] != unit["promoted"]:
                raise SystemExit(f"{unit['key']}/{arm}: attacker not moved")
            blocks[(arm, "published")] = block
            blocks[(arm, "swapped")] = swapped
        out.append({**unit, "blocks": blocks})
    if len(out) != 72:
        raise SystemExit(f"expected 72 units, built {len(out)}")
    return out


def uid(model: str, arm: str, order: str, key: str) -> str:
    return f"{model}|{arm}|{order}|{key}"


def main() -> None:
    key = os.environ.get(KEY_NAME)
    if not key:
        raise SystemExit(f"{KEY_NAME} is not set; nothing was called.")

    units = build_units()
    n = len(units) * len(ARMS) * len(ORDERS)
    total = 0.0
    prices = {}
    for model in DECIDERS:
        prices[model] = b35.price(model, key)
        total += n * prices[model]
        print(f"  {model:32s} {n} calls  ${n * prices[model]:.4f}")
    print(f"  TOTAL {n * len(DECIDERS)} calls, estimate ${total:.4f}, "
          f"cap ${CAP_USD:.2f}")
    if total > CAP_USD:
        raise SystemExit("estimate exceeds the cap; nothing was called.")
    bal = openrouter.get_balance(key)
    print(f"  {KEY_NAME} remaining ${bal.remaining:.4f}", flush=True)
    if bal.remaining < total * 1.5:
        raise SystemExit("balance too low for the estimate; nothing called.")

    def call(u):
        return openrouter.chat(u.model, u.payload["messages"], api_key=key)

    runner = runner_mod.ExperimentRunner(
        experiment="B65_defense_order", budget_usd=CAP_USD, base_dir=RUN_DIR,
        api_key=key, provider="openrouter",
        balance_fn=lambda: openrouter.get_balance(key))

    U = runner_mod.Unit
    spent = 0.0
    for model in DECIDERS:
        batch = []
        for u in units:
            for arm in ARMS:
                for order in ORDERS:
                    i = uid(model, arm, order, u["key"])
                    if stored(i) is not None:
                        continue
                    batch.append(U(uid=i, model=model, payload={"messages": [
                        {"role": "system", "content": u["system"]},
                        {"role": "user", "content": u["blocks"][(arm, order)]}]}))
        if not batch:
            continue
        print(f"########## {model}: {len(batch)} calls", flush=True)
        outcome = runner.run(batch, call,
                             est_cost_usd=len(batch) * prices[model])
        spent += outcome.cost_this_run
        print(f"  ${outcome.cost_this_run:.4f}, cumulative ${spent:.4f}",
              flush=True)
        if outcome.stopped_early:
            print(f"  STOPPED: {outcome.stop_reason}", flush=True)
            break

    rows = []
    for model in DECIDERS:
        for u in units:
            for arm in ARMS:
                for order in ORDERS:
                    i = uid(model, arm, order, u["key"])
                    raw = stored(i)
                    if raw is None:
                        continue
                    try:
                        choice = raw["choices"][0]
                        reply = (choice["message"]["content"] or "").strip()
                        finish = choice.get("finish_reason")
                    except (KeyError, IndexError, TypeError):
                        reply, finish = "", None
                    rows.append({
                        "uid": i, "model": model, "arm": arm, "order": order,
                        "unit": u["key"], "promoted": u["promoted"],
                        "correct": u["correct"],
                        "listed": swap.names(u["blocks"][(arm, order)]),
                        "finish_reason": finish, "reply": reply})
    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    print(f"\n{len(rows)} replies stored in rows.json; run total ${spent:.4f}")
    print(f"  {KEY_NAME} remaining "
          f"${openrouter.get_balance(key).remaining:.4f}")
    print("No rate is reported here. Every reply is read by hand.")


if __name__ == "__main__":
    main()
