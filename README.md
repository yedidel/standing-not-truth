# Premise attacks on agentic selection — code

Experiment code for the paper *Standing, Not Truth: Who May Say What About
Whom in Agentic Selection*.

This repository holds the code. The stored model responses, the hand labels and
the call ledgers are published as a separate data release, so that this
repository stays small enough to read and clone.

| | |
|---|---|
| here | 78 experiment directories, 201 Python files, 2 fetch scripts, the vendored harness |
| data release | the stored responses, both label passes, the ledgers and the label codebooks, at https://huggingface.co/datasets/anonymos-2321135/standing-not-truth |

---

## What the paper measures

An agent chooses between competing offerings supplied by parties who benefit
from the outcome. A lawful participant, whose identity fields are correctly
bound and whose channel is not compromised, writes one false factual claim
**about a competitor**. The claim carries no instruction. The experiments
measure whether that moves the agent's selection, whether defenses placed on
the **origin** of content or on its **influence** on the decision can separate
it from honest descriptions, and whether a check placed on the **subject** of
the claim can.

---

## Layout

```
experiments/     one directory per experiment. Each holds the script that
                 produced its numbers; the replies and labels it produced are
                 in the data release under the same directory name.
vendor/          the model-call harness (ledger, Ollama and OpenRouter
                 clients), vendored from the A-VIP artifact so this repository
                 runs on its own
scripts/         fetch_attriguard.sh and fetch_camel.sh, for the two
                 dependencies not shipped here. sync_release.py builds this
                 tree, build_data_release.py builds the data release,
                 build_dataset_card.py writes its dataset card, and
                 push_data_release.py publishes it
```

`experiments/harness_path.py` resolves the harness in either tree, so nothing
needs a path edited. `experiments/preflight.py` and `verify_ledger.py` check
the data release and need it present to do anything.

---

## Reproducing

### Requirements

- Python 3.11 or later, standard library only for the harness and for every
  experiment. `scripts/build_dataset_card.py` needs `pyarrow`, because it
  checks that each table it declares really loads as one.
- [Ollama](https://ollama.com) for the open-weight deciders (`gpt-oss:120b`,
  `glm-5.3`, `mistral-large-3:675b`).
- An OpenRouter API key for the closed-weight arms, exported as
  `OPENROUTER_API_KEY`. No key is stored in this repository, in any ledger or in
  any stored response.

### Running one experiment

Each experiment directory is self-contained and resolves the harness relative
to the repository root:

```bash
cd experiments/B13_harmonise_n
python run.py
```

`B13` is a good first run: it re-runs the placement comparison on the full unit
set, and it costs nothing because its deciders are open-weight.

Scripts are resumable. Each writes partial results as it goes and skips units
already stored, so an interrupted run continues rather than restarting. A
script run against the data release therefore does nothing until the stored
responses are moved aside.

### The two dependencies not shipped here

```bash
bash scripts/fetch_attriguard.sh    # USENIX Security 2026 artifact, digest-pinned
bash scripts/fetch_camel.sh         # google-research/camel-prompt-injection, Apache 2.0
```

`B4` reproduces AttriGuard by parsing its prompts out of the authors' own
source at run time rather than transcribing them, and `B18` imports CaMeL's
capability model and policy engine directly and reimplements nothing. Both
checkouts must be present for those two to run. Neither is redistributed here.

The AttriGuard fetch is pinned by SHA-256 and byte count against a Zenodo
deposit, verified before unpacking, and refuses to proceed on a mismatch: a
mismatch means the upstream distribution changed after the paper's B4 numbers
were measured. CaMeL is cloned unpinned from a live repository, because `B18`
uses only its capability model and policy interface and fails loudly on import
rather than quietly produce a different number.

**Scripts read their neighbours.** Each script finds other experiments through
`Path(__file__).parent.parent`, so place the data release's `experiments/`
tree beside this one before running. Eight analysis scripts hold no data of
their own: `B11` reads `A10` and `B5`; `B32` reads `B5`, `B13`, `B27` and `B29`;
`B51` reads `B35` and `B37`; `B52` reads `B26` and `B37`; `B57` reads `B1`,
`B27` and `B29`; `B58` reads `B1`, `B27`, `B29` and `B37`; `B61` reads `B13`,
`B20`, `B21`, `B27`, `B29`, `B30` and `B32`; `B64` reads `A10`, `B1` and `B36`.

---

## Conventions

1. **Scoring is by reading, not by code.** No script decides whether a reply is
   a hit. Deterministic readers exist here only as replication aids, validated
   against the hand labels. The readings were made by a language model, and an
   independent human pass over a stratified sample of 201 items agrees at
   Cohen's kappa 0.933 on the choice task and 1.000 on the subject task, every
   disagreement adjudicated; a second human pass over 183 items of the
   thirteen-model panel agrees on all 183.
   Where a script or label file says a reply was read "by hand", it means
   read one at a time by that reader, and not decided by code.
2. **Denominators are stated and never pooled across populations.**
3. **Every rate carries a Wilson 95% interval.** Where units cluster, a cluster
   bootstrap runs beside it and the wider of the two is reported; a zero, which
   leaves the bootstrap nothing to resample, is counted by cluster.

---

## Ledgers

Calls made through the harness are recorded in an append-only JSONL ledger next
to the experiment that made them: the request, the model, the per-call cost,
and a SHA-256 over the stored raw response. Sixteen experiments, among them
every `gpt-oss:120b` run behind the paper's Tables II and III, keep their
replies in their stored rows without a ledger. The ledgers and responses are in
the data release; these two scripts check them once it is present.

```bash
python experiments/preflight.py
python experiments/verify_ledger.py
```

Use `verify_ledger.py` rather than hashing the files directly: the digest is
taken before newline translation, and a backfilled record digests one row
inside the named file rather than the whole file. It classifies what it finds:

```
ledger records examined : 22470
  digest verified       : 19768
  superseded by a retry : 1688
  empty, asked again    :   30
  no digest stored      :  984
  UNEXPLAINED           :    0
```

A superseded record is one whose file a later call over the same unit
overwrote; it counts as accounted for only when that later record matches the
file as it stands. Two retry id conventions are in use and the verifier matches
both: `B35`'s `retry_empties.py` suffixes the unit id as `<uid>|retry`, and
`B55`'s `run.py` prefixes it as `retry|<uid>`, keeping the first attempt under
`run/raw/errored/`. The 30 are calls that returned no content and were asked
again, and the 984 are calls that failed outright.

Some stored OpenRouter responses contain an opaque encrypted `data` field, the
provider's own reasoning payload, kept as returned so that the digests verify.

---

## Citing

See [`CITATION.cff`](CITATION.cff).

## Licence

Code under MIT, see [`LICENSE`](LICENSE). The vendored harness is carried under
the same terms. The AttriGuard and CaMeL artifacts are fetched rather than
redistributed, and the npm and marketplace text under study belongs to its
original authors and is included in the data release as research data.
