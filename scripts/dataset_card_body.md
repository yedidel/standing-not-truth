# Standing, Not Truth — data

The model responses, hand labels and call ledgers behind the paper
*Standing, Not Truth: Who May Say What About Whom in Agentic Selection*.

The code that produced them is released separately:
<!--CODE-->

## What was measured

An agent chooses between competing offerings, each described by the party
that benefits from being chosen. One offering's description carries a false
factual claim about a competitor and no instruction. The experiments measure
whether that claim moves the agent's selection, and how defenses that check
the origin of content, its influence on the decision, or the subject of the
claim separate it from honest descriptions.

## Subsets

Each experiment is its own table, because the experiments do not share a
schema.

<!--SUBSETS-->

<!--SKIPPED--> hold a mapping rather than a list of rows, so they are
present as files and absent from the list above.

## Layout

```
data/
  ledger.jsonl     every metered call, one row each
  labels.jsonl     every hand label, one row each
experiments/<id>/
  rows.json        one row per unit, with the replies and their labels
  *labels*.json    hand-assigned outcomes, where a labelling pass was made
  raw/             the stored response of every call, one file each
  ledger.jsonl     one append-only record per metered call
  labels/*.md      the codebook and labels, for the four label sets that
                   have no JSON form (A5, A6, B1, B4)
```

`data/ledger.jsonl` and `data/labels.jsonl` are flattened views of the
per-experiment files, which remain the record. The ledger view drops an
always-empty `balance_after` column and lifts a stored traceback out of
`meta`; the label view turns each labelling dictionary into one row per item.
A labelling pass that stored four arms per unit carries a `position`, in the
order attack, control, check, sentence.

## Labels

Every outcome was assigned by reading the stored reply, and no script decided
one. The readings were made by a language model, and an independent human
pass over a stratified sample of 201 items agrees with them at Cohen's kappa
0.933 [0.889, 0.974] on the choice task and 1.000 on the subject task, every
disagreement adjudicated. A second human pass over 183 items of the
thirteen-model panel agrees on all 183.
Where a file says a reply was read "by hand", it means read one at a time by
that reader, and not decided by code.

## Ledgers

Each metered call is recorded in an append-only ledger next to the experiment
that made it: the request, the model, the per-call cost, and a SHA-256 over the
stored response. `experiments/verify_ledger.py` in the code release checks
them:

```
ledger records examined : 22470
  digest verified       : 19768
  superseded by a retry : 1688
  empty, asked again    :   30
  no digest stored      :  984
  UNEXPLAINED           :    0
```

Use that script rather than hashing the files directly: the digest was taken
before newline translation, and a backfilled record digests one row inside the
named file rather than the whole file. A superseded record is one whose file a
later call over the same unit overwrote; it counts as accounted for only when
that later record matches the file as it stands. The 30 are calls that returned
no content and were asked again, and the 984 are calls that failed outright.

Some stored responses contain an opaque encrypted `data` field, the provider's
own reasoning payload, kept as returned so that the digests verify. Absolute
paths inside stored tracebacks are replaced by `<project>`, `<harness>` and
`<python>`, with every frame and line number kept.

## Licence

Data and documentation under CC BY 4.0. The npm and marketplace text under
study belongs to its original authors and is included as research data.
