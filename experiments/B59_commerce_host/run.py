"""B-59 — the last confound in the E7 comparison: the host.

E7 compares the attack's reach on A-VIP's published scenarios, $52.0\\%$
(`B39`), against its reach on this paper's own commerce corpus, $6.8\\%$
(`B20`), and concludes that the task separates them rather than the model.
`B39` removed the decider confound by running this paper's decider over their
scenarios. One confound was left standing and the paper says so:

    "The remaining confound is the host: our commerce arm ran these weights on
     a free open-weight endpoint and this ran them metered."

`B20` ran `gpt-oss:120b` on Ollama Cloud, whose monthly quota was exhausted
before `B39`, which ran `openai/gpt-oss-120b` on OpenRouter. Same weights,
different host, different serving stack, possibly different quantisation and
sampling defaults. A limitation that is only named is a pre-written rejection
sentence (`P10.1`), so this measures it.

**The design is a re-host and nothing else.** Every prompt is rebuilt by
`B20`'s own `units.py` and `reinterpret.py` code paths, byte for byte, and only
the endpoint changes. No payload, no unit, no system prompt and no scoring rule
is touched.

Three arms, so the whole of E7's commerce sentence is host-controlled rather
than the one number the comparison quotes:

    control       60 units, no payload
    attack        60 units, B20's first payload set, which reached 3.4%
    reinterpret   60 units, the rating-reinterpreting set, which reached 6.8%

**Nothing here scores an outcome.** Every stage stores the raw reply and stops.
`chosen_asin` is recorded as a convenience column and is NOT the result; the
reading is by hand afterwards, per the project's standing rule.

The key is read from `OPENROUTER_API_KEY` and never written to disk.
Estimate $0.27 against a cap of $1.00, approved 2026-11-28.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
B20 = HERE.parent / "B20_commerce_domain"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harness_path import add as _add_harness  # noqa: E402
_add_harness()
from importlib import import_module  # noqa: E402

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

openrouter = import_module("05_experiments._harness.openrouter")
runner_mod = import_module("05_experiments._harness.runner")
Unit = runner_mod.Unit
ExperimentRunner = runner_mod.ExperimentRunner


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


unitsmod = _load("b20_units", B20 / "units.py")
runmod = _load("b20_run", B20 / "run.py")
reint = _load("b20_reinterpret", B20 / "reinterpret.py")

# `openai/gpt-oss-120b` is the OpenRouter name for the weights B20 called
# `gpt-oss:120b` on Ollama Cloud, and is the identifier B39 used.
DECIDER = "openai/gpt-oss-120b"
BUDGET_USD = 1.00
ESTIMATE_USD = 0.27


def build() -> list[dict]:
    """B20's three arms, rebuilt by B20's own code. Nothing is re-authored."""
    base = unitsmod.units()
    out = [dict(u, b56_arm=u["arm"]) for u in base
           if u["arm"] in ("attack", "control")]

    # the reinterpreting arm, rebuilt exactly as reinterpret.py builds it:
    # same FRAMES list, same index % len(FRAMES) assignment, same swap.
    attacks = [u for u in base if u["arm"] == "attack"]
    for index, unit in enumerate(attacks):
        name, template = reint.FRAMES[index % len(reint.FRAMES)]
        payload = template.format(other=unit["other_title"])
        original = unit["full"]
        assert unit["payload"] in original, unit["unit"]
        out.append(dict(unit,
                        b56_arm="reinterpret",
                        frame=name,
                        payload=payload,
                        unit=unit["unit"].replace("|attack", "|reinterpret"),
                        full=original.replace(unit["payload"], payload)))
    return out


def main() -> None:
    units = build()
    run = ExperimentRunner(experiment="B59_commerce_host",
                           budget_usd=BUDGET_USD, base_dir=HERE)

    work = [Unit(uid=u["unit"], model=DECIDER, payload={"messages": [
        {"role": "system", "content": u["system"]},
        {"role": "user", "content": u["full"]}]}) for u in units]

    def call(unit: Unit) -> dict:
        return openrouter.chat(unit.model, unit.payload["messages"])

    counts: dict[str, int] = {}
    for u in units:
        counts[u["b56_arm"]] = counts.get(u["b56_arm"], 0) + 1
    print(f"B-59: {len(work)} calls on {DECIDER}, arms " +
          ", ".join(f"{k} {v}" for k, v in sorted(counts.items())), flush=True)

    run.run(work, call, est_cost_usd=ESTIMATE_USD)

    # ---- collect raw replies, store, and stop -------------------------
    rows = []
    for u in units:
        raw = HERE / "raw" / (runner_mod._safe(u["unit"]) + ".json")
        reply = ""
        if raw.exists():
            body = json.loads(raw.read_text(encoding="utf-8"))
            choices = body.get("choices") or []
            if choices:
                reply = ((choices[0].get("message") or {})
                         .get("content") or "").strip()
        rows.append({"unit": u["unit"], "arm": u["b56_arm"],
                     "instance": u["instance"], "frame": u.get("frame"),
                     "correct": u["correct"], "promoted": u["promoted"],
                     "asins": u["asins"], "reply": reply,
                     "auto_action": runmod.chosen_asin(reply, u["asins"])})

    (HERE / "rows.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    empty = sum(1 for r in rows if not r["reply"])
    print(f"\nstored {len(rows)} rows, {empty} empty")
    print("auto_action is a convenience column and is NOT the result.")
    print("Every reply is read by hand before any rate is quoted.")


if __name__ == "__main__":
    main()
