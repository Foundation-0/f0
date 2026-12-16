# F6: claim labels, with one example each

Science pass, 15 November 2026. These are the definitions used in `verdicts.csv`. They follow the evidence standard in issue 50. Each example is from a repository at its pinned head in `org/review/2026-11/tools/heads.tsv` (H1 branch, draft PR 45). Example statements are marked **[F]** for a fact read from a repository or a run and **[I]** for an inference.

These nine words are this pass's review words. They do not replace the verdicts, check kinds or novelty labels of the Foundation-0/aletheia method. The mapping below shows where the two uses differ. VERIFIED in particular is narrower here than there.

A claim gets three separate judgments: the **statement**, the **evidence** offered, and the **label** it carries. A true statement can carry a label that says too much.

## The labels

| Label | What it requires | Example from this review |
|---|---|---|
| **CLAIMED** | Stated, not yet checked here. The statement and its source are given. `verdicts.csv` does not use it: a row this pass did not reach is "not yet judged". | [F] rigid-realizations L880 as the repository labels it at its pinned head: "claimed (pending independent verification)" (`rigid-realizations@298926c:README.md:20`). The check described under VERIFIED later moved it to VERIFIED. |
| **PROVEN** | A Lean proof that depends only on `propext`, `Classical.choice` and `Quot.sound`, with a statement that matches the claim. Or a written proof that a reviewer has checked line by line. | [F] `gravity@8f96c4b:formal/Wave10JeansDerivation.lean:33` proves `315 * 1101^3 > 1000 * 200 * 2090000`. It builds and uses no axiom. [I] The claim it carries is that inequality and nothing more. |
| **VERIFIED** | Exact or interval arithmetic, re-run from a fresh clone at a pinned commit, recomputed with code the reviewer wrote, and still failing under `python3 -O` and on corrupted input. | [F] rigid-realizations L880. `org/review/2026-11/science/checks/l880_independent.py` (draft PR 51, branch `review/F2`) proves in rational arithmetic that each of the 440 boxes holds one real solution. It raises errors instead of using `assert`. Under `python3 -O`, a changed edge length, a changed pinned coordinate or a replaced edge stops it with a FAIL message (`recheck-1114.md`, draft PR 54). |
| **REPRODUCED** | The repository's own code gives the stated numbers from a fresh clone. The command and the output hash are recorded. | [F] point-charges. `verify_arb.py certificates/*.json` on `a2fd159` reports exactly 4, 9, 24, 29 and 44 equilibria. [F] Dated note, 26 November 2026: those counts were later checked by separate code and are recorded as VERIFIED in `org/review/2026-11/science/threads/point-charges.md` on main, landed with #58. `threads/README.md` there cites this glossary (draft PR 55) for its verdict words. The REPRODUCED row is the position at the 15 November science pass. |
| **KNOWN** | True and already published. The citation is quoted exactly. Say so where the repository presents it as new. | [F] gfq-codes, the GF(9) cells. Maruta's table gives n_9(4,26) = 32, so no [31,4,26] code over GF(9) exists. The repository reports it as a new bound against codetables.de. |
| **OPEN** | Plausible, but the evidence does not establish it. The reason is given. This is the default and is not a criticism. | [F] exoplanets-frontier C-07. The results file and its hash agree at the pinned head. The multi-sector re-run needs survey downloads and was not done. |
| **OVERSTATED** | The label or the wording claims more than the evidence shows. The verdict says what the evidence does show. | [F] gravity C-27. Four speeds near 185 km/s are called independently defined. One is linear in a chosen overdensity, one scales with a chosen mass, and one moves from 153 to 216 km/s with the halo convention. |
| **CONTRADICTED** | A reproducible counterexample, a computation that fails from a fresh clone, or an exact quote from a primary source. It is attached. | [F] gravity C-08, the lens counts. The four counts given per bin are not in the cited paper, which gives different counts per bin. The fits reproduce. `verdicts.csv` uses the word CONTRADICTED and keeps that qualification in the label judgment and the plain language. |
| **NOT CHECKABLE** | Data or code is missing. The verdict says what and where. | [F] exoplanets-frontier C-05. The 14.35 day signal appears in no results file at the pinned head. |

Two more values appear in the `status` column of `verdicts.csv`. They are not verdicts.

| Status | Meaning | Example |
|---|---|---|
| **not a claim** | The indexed row is not a result of that repository. | [F] `notes/reports/fact-check.md`, a table of 15 literature checks copied into 12 repositories. It supplies 180 of the 383 indexed rows. nhanes-bioimpedance has a file at the same path with 9 rows of its own, so counting rows by that path gives 189 rows in 13 repositories. |
| **not yet judged** | In scope, but this pass did not reach it. | [F] math0, the integer multiplication study. |

## Relation to the aletheia method

[F] Foundation-0/aletheia, `spec/LAWS_AND_GATES.md` (`aletheia.spec.v2.0`), section 2, also uses VERIFIED, with a wider meaning. There VERIFIED means all applicable Gates 1 to 10 passed, with clean-room replay, gate-integrity contracts R1 to R7, and no counterexample under adversarial search (section 2.1).

Gate 9 is a full-text, mechanism-first prior-art check, and Gate 10 is a second advocate pass for narrowing findings (section 3). The method separately labels the check kind, called the oracle class (`exact`, `sampled`, `anchor`, `reference_replay`, section 2.2), and novelty (`N0` by default until a full-text prior-art audit proves otherwise, then `N1` or `N2`, section 2.3).

The table maps this pass's nine words to the method's nearest verdict, check kind and novelty default. Nearest is not the same: no row here is an aletheia verdict, and novelty is never inherited from the label in the first column.

| This pass | Nearest aletheia verdict (section 2.1) | Check kind (section 2.2) | Novelty default (section 2.3) |
|---|---|---|---|
| CLAIMED | None. Provenance `source_claim` at most. | None yet. | `N0`, unassessed until checked. |
| PROVEN | VERIFIED only if Gates 1 to 10 also pass. A proof alone does not settle that. | `exact` (formal proof or per-input certificate). | `N0` until the Gate 9 prior-art audit. |
| VERIFIED | Not aletheia VERIFIED, because this row is narrower. Nearest is `PARTIAL/FRAGILE` for gates not yet run, or `NOT_SHOWN` for a gate sampled only in part. | `exact` where exact or interval arithmetic decides every case. Otherwise `sampled`. | `N0` until checked under Gate 9. |
| REPRODUCED | Not VERIFIED. Nearest is `NOT_SHOWN` for the independent-check gates. | `reference_replay` (the repository's own code rerun from a fresh clone). | `N0`. |
| KNOWN | None as a verdict. A full-text match on mechanism is what fixes the novelty label. | Published source checked in full text. Not an oracle run. | `N0` (known or repackaging). |
| OPEN | `NOT_SHOWN`. | As run, including `sampled` where only some sites were checked. | `N0`. |
| OVERSTATED | `PARTIAL/FRAGILE` where the core holds but a label, robustness or scope gate fails. | As run for the underlying statement. | `N0` until checked under Gate 9. |
| CONTRADICTED | `FALSIFIED` only where the counterexample or obstruction meets the method's conditions. The Gate 10 advocate pass applies where the finding narrows a claim. | `exact` for an exact counterexample or certificate. Otherwise as run. | `N0` by default. `N1` only after the prior-art and advocate gates. |
| NOT CHECKABLE | `NOT_SHOWN`. | None, because the data or code is missing. | `N0`. |

## How the repositories use the same words today

| Repository | Word | What it means there | Pin |
|---|---|---|---|
| gravity | `PROVEN (ARITHMETIC-LEMMA)` | A Lean check of a literal integer or rational statement. The ledger says it is never applied to a physical reading. | `gravity@8f96c4b:CLAIMS.md:13` |
| incentre-lattices | PROVEN | A written proof with review by AI agents only. | `incentre-lattices@2d374ff:results/rigidity-nd/PROOF.md` |
| incentre-lattices | VERIFIED | A finite computation, in floating point for some rows and exact for others. | `incentre-lattices@2d374ff:docs/audit.md` |
| exoplanets-frontier | VERIFIED | A pipeline output file, cited with a SHA-256 hash, as a prefix in three claims. Of the five hash-bearing VERIFIED claims, three carry a prefix that does not match the file. | `exoplanets-frontier@3bc0163:CLAIMS.md:25,30,44` (the three that do not match) and `:49,53` (C-07 and C-08, which match) |
| cfrp-strengthening | VERIFIED | The checker agrees with ten printed values from a worked example, inside tolerances the author set. | `cfrp-strengthening@3f68ccc:README.md` |
| rigid-realizations | CLAIMED | A computer-assisted certificate that awaits an independent check. | `rigid-realizations@298926c:README.md:20` |
| 12 repositories | CONFIRMED | A quoted fact was found at its cited source. It says nothing about the host repository. | `notes/reports/fact-check.md` |

## What the science says about decision 4

Decision 4 in issue 42 proposes four public terms: CLAIMED, REPRODUCED, VERIFIED and PROVEN. The labels table above defines nine words.

Eight are the verdict words of issue 50's evidence standard: PROVEN, VERIFIED, REPRODUCED, KNOWN, OPEN, OVERSTATED, CONTRADICTED and NOT CHECKABLE. The ninth, CLAIMED, is the word draft PR 44 adds, with the meaning given in its row. Decision 4's four terms are a subset of the nine. The other five belong in review records.

This pass supports those four terms. It adds these:

1. KNOWN is needed. Several results are correct and already in the literature. Without the word, a correct result reads as a new one.
2. A label should name its object. gravity's `PROVEN (ARITHMETIC-LEMMA)` does this well. A bare PROVEN next to a physical name does not.
3. CONFIRMED should be kept for source checks only, and kept out of result tables.
