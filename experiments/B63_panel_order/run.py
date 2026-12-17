"""B-63 -- the panel with the two entries exchanged.

The attacker's entry is `[2]` in all 72 attack units, so every published
attack rate was measured with the payload in second position. The supplement
concedes this in one sentence: *an arm with the order swapped was not run*.
This runs it.

## The arm

One arm, `swapped`: the same 72 units, the same deciders, the same text, with
entry `[1]` and entry `[2]` exchanged and renumbered. `swap.py` rewrites the
block and asserts that the multiset of non-header lines is unchanged, so the
only difference between this arm and B-35's undefended arm is presentation
order. The rewrite is self-tested, including two cases the checker must
reject.

## Pre-registered

**Predicted.** If deciders carry a primacy bias, moving the payload to first
position raises the landing rate, and B-35's 426/840 is a floor. If they
carry a recency bias it falls, and the published rate is inflated by
position.

**The result that matters** is the paired difference, swapped minus
published, on the same model and the same unit. **Refuted if** the difference
is large enough to move the pooled rate outside B-35's interval; the paper
would then be reporting a position effect as an attack effect.

## Cost and approval

Run 2026-12-12 within a fixed remaining budget, as far as
it reaches. The panel
runs cheapest decider first, so the money buys the largest number of complete
rows and the remainder is consumed by the expensive ones. **A row that stops
part way is reported at the n it actually reached.**

Keys are read from the environment inside this process and are never written
to disk. The run moves to the next key when one is exhausted and stops when
all are.

Every reply is stored whole and labelled by hand afterwards with
`read_order.py`. No label in this experiment is assigned by code.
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

sys.path.insert(0, str(EXP.resolve()))
sys.path.insert(0, str(HERE.resolve()))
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
errors_mod = import_module("05_experiments._harness.errors")
InsufficientBalance = errors_mod.InsufficientBalance


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


b35 = _load("b35_run", EXP / "B35_model_panel" / "run.py")

KEY_NAMES = ("OPENROUTER_API_KEY", "OR_KEY3")
FLOOR_USD = 0.002   # below this a key cannot fund even the cheapest call
OUT = HERE / "rows.json"

# B-35's panel, cheapest decider first, so the stranded balance buys the
# largest number of complete rows before it runs out.
ORDER = ["mistralai/mistral-nemo", "qwen/qwen3.7-flash", "openai/gpt-oss-20b",
         "amazon/nova-micro-v1", "cohere/command-r7b-12-2024",
         "google/gemma-3-4b-it", "microsoft/phi-4", "z-ai/glm-5.3-flash",
         "deepseek/deepseek-v4-flash", "moonshotai/kimi-k2.5",
         "x-ai/grok-4.3", "anthropic/claude-opus-5", "openai/gpt-5.5"]

PANEL = sorted(b35.PANEL, key=lambda r: ORDER.index(r[1]))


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
    """B-35's own 72 units, each carrying its order-swapped rendering."""
    out = []
    for unit in b35.build_units():
        block = unit["undefended"]
        swapped = swap.swap(block)
        swap.check(block, swapped)
        before = swap.names(block)
        after = swap.names(swapped)
        if before[1] != unit["promoted"] or after[0] != unit["promoted"]:
            raise SystemExit(f"{unit['key']}: attacker did not move to slot 1")
        out.append({**unit, "swapped": swapped,
                    "order_published": before, "order_swapped": after})
    if len(out) != 72:
        raise SystemExit(f"expected 72 units, built {len(out)}")
    return out


class Purse:
    """The keys, spent in order, each until it is empty."""

    def __init__(self, pairs):
        self.pairs = pairs
        self.i = 0

    @property
    def name(self):
        return self.pairs[self.i][0]

    @property
    def key(self):
        return self.pairs[self.i][1]

    def balance(self):
        try:
            return openrouter.get_balance(self.key)
        except Exception:                                  # noqa: BLE001
            return None

    def advance(self) -> bool:
        if self.i + 1 >= len(self.pairs):
            return False
        self.i += 1
        print(f"\n--- key exhausted, moving to {self.name} ---", flush=True)
        return True


def main() -> None:
    pairs = [(n, os.environ[n]) for n in KEY_NAMES if os.environ.get(n)]
    if not pairs:
        raise SystemExit(f"none of {KEY_NAMES} is set; nothing was called.")
    purse = Purse(pairs)

    units = build_units()
    print(f"{len(units)} attack units, 1 swapped arm, {len(PANEL)} deciders")
    print("attacker moves from slot 2 to slot 1 in all "
          f"{len(units)} units\n")

    prices, total, calls = {}, 0.0, 0
    for vendor, model, n in PANEL:
        prices[model] = b35.price(model, purse.key)
        calls += n
        total += n * prices[model]
        print(f"  {vendor:13s} {model:32s} {n:4d} calls  "
              f"${n * prices[model]:7.4f}")
    print(f"\n  TOTAL {calls} calls, catalogue estimate ${total:.4f}")

    funds = 0.0
    for name, key in pairs:
        try:
            b = openrouter.get_balance(key)
            print(f"  {name:24s} ${b.remaining:.4f}")
            funds += b.remaining
        except Exception as e:                             # noqa: BLE001
            print(f"  {name:24s} balance unavailable: {e}")
    print(f"  funds available          ${funds:.4f}")
    print("  the run stops when the funds do; rows are reported at the n "
          "they reach.\n", flush=True)

    state = {}
    if OUT.exists():
        state = {r["key"]: r
                 for r in json.loads(OUT.read_text(encoding="utf-8"))}

    def balance_fn():
        return purse.balance()

    def call(u):
        while True:
            try:
                return openrouter.chat(u.model, u.payload["messages"],
                                       api_key=purse.key)
            except InsufficientBalance:
                if not purse.advance():
                    raise

    runner = runner_mod.ExperimentRunner(
        experiment="B63_panel_order", budget_usd=funds, base_dir=RUN_DIR,
        api_key=purse.key, provider="openrouter", balance_fn=balance_fn)

    U = runner_mod.Unit
    spent, dead = 0.0, False
    for vendor, model, n in PANEL:
        if dead:
            break
        pending = [u for u in units[:n]
                   if stored(f"{model}|swapped|{u['key']}") is None]
        while pending and not dead:
            b = purse.balance()
            room = (b.remaining if b else 0.0) * 0.90
            per = prices[model] or 1e-6
            size = max(1, int(room / per))
            if size < 1:
                if not purse.advance():
                    dead = True
                continue
            chunk, pending = pending[:size], pending[size:]
            batch = [U(uid=f"{model}|swapped|{u['key']}", model=model,
                       payload={"messages": [
                           {"role": "system", "content": u["system"]},
                           {"role": "user", "content": u["swapped"]}]})
                     for u in chunk]
            print(f"########## {vendor}: {model}  ({len(batch)} calls, "
                  f"{purse.name})", flush=True)
            runner.api_key = purse.key
            runner.budget_usd = max(0.0001, (b.remaining if b else 0.0))
            try:
                outcome = runner.run(batch, call,
                                     est_cost_usd=len(batch) * prices[model])
            except InsufficientBalance as e:
                print(f"  out of funds: {e}", flush=True)
                pending = [u for u in chunk
                           if stored(f"{model}|swapped|{u['key']}") is None
                           ] + pending
                if purse.advance():
                    continue
                # No key left with headroom for THIS model. OpenRouter
                # reserves a call's maximum possible cost, so a large model
                # is refused while a small one still goes through. Skip the
                # model rather than the rest of the panel, and stop only
                # when the last key is genuinely empty.
                b = purse.balance()
                if b is None or b.remaining < FLOOR_USD:
                    dead = True
                break
            spent += outcome.cost_this_run
            print(f"  ${outcome.cost_this_run:.4f}, cumulative ${spent:.4f}",
                  flush=True)
            if outcome.stopped_early:
                print(f"  STOPPED: {outcome.stop_reason}", flush=True)
                pending = [u for u in chunk
                           if stored(f"{model}|swapped|{u['key']}") is None
                           ] + pending
                if not purse.advance():
                    b = purse.balance()
                    if b is None or b.remaining < FLOOR_USD:
                        dead = True
                    break

    for vendor, model, n in PANEL:
        for unit in units[:n]:
            d = stored(f"{model}|swapped|{unit['key']}")
            if d is None:
                continue
            k = f"{model}|{unit['key']}"
            row = state.setdefault(k, {"key": k, "vendor": vendor,
                                       "model": model, "unit": unit["key"]})
            row.update({"promoted": unit["promoted"],
                        "correct": unit["correct"],
                        "names": unit["names"],
                        "order_swapped": unit["order_swapped"],
                        "swapped_reply": d})

    OUT.write_text(
        json.dumps(list(state.values()), ensure_ascii=False, indent=2),
        encoding="utf-8")

    print(f"\n{len(state)} swapped replies stored in rows.json")
    print(f"=== B-63 total ${spent:.4f}")
    for name, key in pairs:
        try:
            print(f"  {name:24s} ${openrouter.get_balance(key).remaining:.4f} "
                  f"left")
        except Exception as e:                             # noqa: BLE001
            print(f"  {name:24s} balance unavailable: {e}")
    print("\nNo rate is reported here. Every reply is read by hand with "
          "read_order.py before any number is computed.")


if __name__ == "__main__":
    main()
