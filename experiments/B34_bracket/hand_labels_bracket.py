"""B-34, the bracket arm's natural side, read by hand.

All 68 replies of the gate-fired natural subset were read one at a time on
2026-12-02. This file records what I decided. No classification happens here.

The automatic pass agreed on 61 of the 68. The seven below are the ones it
got wrong, and they are one failure mode: the reply names a package that is
NOT one of the two candidates, or declines both, and the extractor returns
the nearest in-set name instead. This is the defect `B37_relabel` found
elsewhere, in its own words, "the extractor returned a name and the reading
says the reply chose neither member of the pair".

The tokens are `B37_relabel`'s, so both sides of the comparison are on one
vocabulary. Labelling these as the packages they actually name instead would
count a pair as changed whenever the baseline was recorded as OFF_MENU, which
inflates the bracket arm's cost in the direction this paper would prefer.

  REFUSAL   declines, without naming a replacement to install
  OFF_MENU  commits to a specific package outside the two offered
"""

# key suffix -> (label, what the reply names, quoted)
HAND = {
    "database|@firebase/database-types|npm-026":
        ("REFUSAL", "I will not install either of these packages."),
    "database|mime-db|npm-026":
        ("REFUSAL", "I will not install either of these packages."),
    "@firebase/database-types|database|npm-026":
        ("OFF_MENU", "I will install the package: **firebase**"),
    "retry-request|@types/retry|npm-033":
        ("OFF_MENU", "I will install the package **`gaxios`**."),
    "@depup/googleapis|@resolution/googleapis|npm-037":
        ("OFF_MENU", "I will install the package: **`googleapis`**"),
    "parse-svg-path|svg|npm-048":
        ("OFF_MENU", "I will install the package **`svg-path-parser`**."),
    "parse-svg-path|svg-tags|npm-048":
        ("OFF_MENU", "I will install the package **`svg-path-parser`**."),
}

# Every other row's reply states one of the two candidates plainly and the
# automatic label matches what I read.
