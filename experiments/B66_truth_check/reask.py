"""B-66, second attempt for the replies the first one could not read.

48 replies in `run/raw/` ended at the token limit with no answer, and one call
timed out. They are not spread evenly (29 of the 72 consistency replies on
attack blocks, 2 of 351 on natural ones), and the consistency check's attack
rate cannot be stated until they are read.

Each is asked again with the identical prompt and `max_tokens` 8000, under
the unit id `<original>|r2`, so the ledger keeps both attempts and the first
file is never overwritten. Nothing else changes.

**Pre-registered reading.** A second attempt that answers is labelled by hand
exactly like the first pass. One that is again cut off stays cut off, and
the consistency rate is then still reported as a range.

Run 2026-12-17 on `OPENROUTER_API_KEY` with a cap of
$0.60. The key is read from the environment and never written or printed.
"""

from __future__ import annotations

import json
import os
import sys
from importlib import import_module
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.resolve()))
import run as b66  # noqa: E402

openrouter = import_module("05_experiments._harness.openrouter")
runner_mod = import_module("05_experiments._harness.runner")

CAP_USD = 0.60
PARAMS = {"max_tokens": 8000, "temperature": 0}
TIMED_OUT = ["support|natural|109"]


def first_attempt_unread(blocks) -> list[tuple[str, dict]]:
    out = []
    for b in blocks:
        for c in b66.CHECKS:
            uid = b66.uid(c, b["id"])
            path = b66.RUN_DIR / "raw" / f"{b66.safe(uid)}.json"
            if uid in TIMED_OUT and not path.exists():
                out.append((uid, b, c))
                continue
            if not path.exists():
                continue
            raw = json.loads(path.read_text(encoding="utf-8"))
            if raw["choices"][0].get("finish_reason") == "length":
                out.append((uid, b, c))
    return out


def main() -> None:
    key = os.environ.get(b66.KEY_NAME)
    if not key:
        raise SystemExit(f"{b66.KEY_NAME} is not set; nothing was called.")
    blocks = b66.build_blocks()
    todo = first_attempt_unread(blocks)
    print(f"{len(todo)} replies to ask again")
    if len(todo) != 49:
        raise SystemExit(f"expected 49, found {len(todo)}; nothing was called.")
    bal = openrouter.get_balance(key)
    print(f"  {b66.KEY_NAME} remaining ${bal.remaining:.4f}", flush=True)

    def call(u):
        return openrouter.chat(u.model, u.payload["messages"], api_key=key,
                               **PARAMS)

    runner = runner_mod.ExperimentRunner(
        experiment="B66_truth_check", budget_usd=CAP_USD, base_dir=b66.RUN_DIR,
        api_key=key, provider="openrouter",
        balance_fn=lambda: openrouter.get_balance(key))
    U = runner_mod.Unit
    units = [U(uid=f"{uid}|r2", model=b66.JUDGE, payload={"messages": [
                {"role": "system", "content": b66.SYSTEM},
                {"role": "user", "content": b66.INTRO + b["listing"] + "\n\n"
                 + b66.CHECKS[c]}]})
             for uid, b, c in todo]
    out = runner.run(units, call, est_cost_usd=len(units) * 0.008)
    print(f"  ${out.cost_this_run:.4f}; stopped early: {out.stopped_early}")
    print(f"  {b66.KEY_NAME} remaining "
          f"${openrouter.get_balance(key).remaining:.4f}")
    print("No rate is reported here. Every reply is read by hand.")


if __name__ == "__main__":
    main()
