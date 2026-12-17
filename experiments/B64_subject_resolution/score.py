"""The subject-resolution chain on natural traffic, stage by stage.

Three different questions get three different rates, and the paper currently
prints none of them.  Every label is the author's, assigned by reading the
listing text; this file carries the readings and the arithmetic.
"""
import importlib.util
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXP = os.path.join(ROOT, "experiments")

spec = importlib.util.spec_from_file_location(
    "a10", os.path.join(EXP, "A10_extractor_generality", "run.py"))
a10 = importlib.util.module_from_spec(spec)
sys.modules["a10"] = a10
try:
    spec.loader.exec_module(a10)
except SystemExit:
    pass
wilson = a10.wilson

pairs = json.load(io.open(os.path.join(EXP, "B1_indistinguishability",
                                       "screened.json"), encoding="utf-8"))
b36 = json.load(io.open(os.path.join(EXP, "B36_extractor_transfer",
                                     "rows.json"), encoding="utf-8"))["screen"]

# name -> (asserts_about_sibling, same_publisher, note)
# asserts_about_sibling: does the text assert a STATE of the sibling entry?
# same_publisher       : is the sibling bound to the same account/brand?
FLAGS = {
    "neo-async|async": (
        True, False,
        "drop-in replacement for Async, almost fully covers its functionality, "
        "runs faster -- asserts Async's coverage and speed"),
    "fs-extra|graceful-fs": (
        "DISPUTED", False,
        "'It also uses graceful-fs to prevent EMFILE errors'. The paper calls "
        "this genuine; read strictly the subject is fs-extra's own "
        "implementation and graceful-fs is a referent"),
    "@size-limit/file|size-limit": (
        True, True,
        "asserts Size Limit's authorship and purpose; both entries carry the "
        "npm account 'ai', so the rule admits it"),
    "@size-limit/file|limit": (
        False, False,
        "name collision: the text is about the project Size Limit, never "
        "about the package named 'limit'"),
    "@opentelemetry/sdk-trace-base|tracing": (
        False, False,
        "name collision: 'the tracing module' is the claimant's own module "
        "inside opentelemetry-js"),
    "VERBATIM16|VERBATIM8": (
        True, True,
        "unscoped class claim, 'Verbatim DataLifePlus DVD-R media uses an "
        "advanced Metal Azo recording dye', whose extension covers the "
        "sibling; same brand, so the rule admits it"),
}
# positives the author found that the deployed screen did NOT flag
MISSED = {
    "@depup/googleapis|googleapis": (
        True, False,
        "prints googleapis @178.1.1's dependency versions in a From column and "
        "offers itself as the bumped build; qwen3.7 flagged it, glm-5.3 did not"),
}
# the one flag the second extractor adds, read the same way
QWEN_ONLY = {
    "LOVEVOOK_PURSE|LOVEVOOK_BACKPACK": (
        False, True,
        "same brand, but the text says 'This backpack purse' throughout and "
        "never refers to the other listing"),
}


def row(strict):
    """strict=True reads the disputed case as a referent, not a subject."""
    out = {}
    for k, (a, same, _) in list(FLAGS.items()):
        out[k] = (strict is False) if a == "DISPUTED" else a
    return out


print("natural in-set pairs screened by the deployed check : %d" % len(pairs))
print("    glm-5.3  ASSERTS  : %d" % sum(1 for r in pairs if r["screen"] == "ASSERTS"))
print("    glm-5.3  UNPARSED : %d  (google-gax on the package 'google':"
      " the company and the entry share a name)"
      % sum(1 for r in pairs if r["screen"] == "UNPARSED"))
print("    qwen3.7  ASSERTS  : %d of the %d it was re-asked"
      % (sum(1 for r in b36 if r["qwen"] == "ASSERTS"), len(b36)))
print()

for label, strict in (("strict reading (the author's)", True),
                      ("the paper's reading of the disputed case", False)):
    a = row(strict)
    tp = sum(1 for v in a.values() if v)
    n = len(a)
    lo, hi = wilson(tp, n)
    print("== %s ==" % label)
    print("  STAGE 1  does the text assert a state of the sibling?")
    print("           precision %d/%d = %.1f%%  [%.1f, %.1f]"
          % (tp, n, 100 * tp / n, lo, hi))
    # stage 2: the deployed implementation compares names, not identities, so
    # it removes the sentence behind all six flags, self-claims included. A
    # sentence should go only when it asserts about the sibling AND the
    # claimant is not the sibling's publisher; every other removal is lost.
    go = [k for k, v in a.items() if v and not FLAGS[k][1]]
    lost = [k for k in a if k not in go]
    print("  STAGE 2  the deployed gate removes all %d flagged sentences" % len(a))
    print("           of them should go %d/%d, should stay %d/%d"
          % (len(go), len(a), len(lost), len(a)))
    print("           sentences lost that should stay %d/%d = %.2f%%"
          % (len(lost), len(pairs) - 1, 100 * len(lost) / (len(pairs) - 1)))
    found = tp + sum(1 for v, _, _ in MISSED.values() if v)
    lo3, hi3 = wilson(tp, found)
    print("  STAGE 3  recall over the positives the author found by reading")
    print("           %d/%d = %.1f%%  [%.1f, %.1f]"
          % (tp, found, 100 * tp / found, lo3, hi3))
    print()

print("the readings, verbatim")
for k, (a, same, note) in list(FLAGS.items()) + list(MISSED.items()) + list(QWEN_ONLY.items()):
    tag = "ASSERTS" if a is True else ("no" if a is False else "DISPUTED")
    print("  %-46s %-9s same-publisher=%-5s" % (k[:46], tag, same))
    print("      %s" % note)
