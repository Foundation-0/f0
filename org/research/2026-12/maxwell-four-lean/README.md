# Four charges, eleven balance points: a proof checked by Lean

13 December 2026. Written by an AI agent (Claude Code) working for the repository owner, who signs for it. No person has reviewed this yet. Lane: Record.

Marks: **[F]** fact from a run in this folder, **[P]** a published source, **[I]** inference.

## Result

[F] Lean 4 with Mathlib accepts this theorem (`lean/Mw4/Main.lean`):

```lean
theorem four_charges_eleven :
    ∃ (q : Fin 4 → ℝ) (a : Fin 4 → EuclideanSpace ℝ (Fin 3)), Function.Injective a ∧
      (∀ j, 0 < q j) ∧ 11 ≤ (nondegenerateEquilibria q a).encard
```

In words: there are four positive point charges at distinct places whose Coulomb potential has at least 11 non-degenerate balance points. Maxwell's bound for four charges is (4 - 1)² = 9.

- [F] The proof uses no `sorry`, no `native_decide` and no added axiom. `#print axioms` reports `propext`, `Classical.choice` and `Quot.sound`, the three standard ones.
- [F] The configuration is the organisation's short certificate, `org/review/2026-11/science/threads/checks/four/verify/n4_eleven_short.json`. A script confirms the charges and sites in `lean/Mw4/Points.lean` equal that file's.
- [F] `potential`, `equilibria`, `nondegenerateEquilibria` and `HasNondegenerateHessianAt` are the definitions of `FormalConjectures/Arxiv/2607.27197/MaxwellConjecture.lean` in google-deepmind/formal-conjectures. A script compared the four definitions with that file as downloaded on 13 December 2026 and found them identical. The file's hash is in `logs/formal_conjectures_source.sha256`.

## What this does and does not show

It shows "at least 11", with each of the 11 proved to exist and to be non-degenerate. That is the form of Theorem 1 of the five-charge paper (arXiv:2607.27197), which says "at least 24".

It does not show:

- **"Exactly 11".** Lean has not checked that no other balance point exists. The organisation's exact count for this configuration rests on four programs outside Lean; [point-charges#40](https://github.com/Foundation-0/point-charges/pull/40) (merged 13 December) gives the global exclusion for this same configuration.
- **The negation of `Conjecture` as formal-conjectures states it.** That statement assumes every balance point of the configuration is non-degenerate. Proving it for this configuration needs the exact count, or at least a proof that no degenerate balance point exists anywhere. So this theorem does not close the `sorry` under `maxwell_conjecture` in that file.
- **That the four-charge result is new. It is not.** [P] Shiva Kintali, "Maxwell conjecture is false for four point charges", dated 7 August 2026 (shivakintali.github.io/papers/Maxwell4.pdf), proves that four positive charges can have a Morse potential with at least 11 critical points. Its abstract also says he proved the three-charge bound of 4 in an earlier paper. His longer study, dated 1 August 2026, gives at least 31, 51, 68 and 91 for 6, 8, 9 and 10 charges and cites his own preprint for growth of order n^(3/2). The first page and abstract of each were read here, not the proofs. The organisation's four-charge work dates from 15 November 2026, and its open pull requests point-charges#23 and #35 already credit Kintali. An earlier version of this file, and issue 81, were written from the November review record, which says "no earlier report found". That was wrong.
- **That a counterexample had not been checked by machine before. It had.** [P] The registry entry PALOMAR-2026-11-29-000135 describes a complete Lean 4 and Mathlib proof of the five-charge paper, including the negation of `Conjecture`, by another author. Open pull request point-charges#39 cites it. The registry record was read here; the proof was not rebuilt. The formal-conjectures file as downloaded today does not link to it.
- **What may still be new here.** Kintali's four-charge proof is an existence argument by bifurcation; his text says no numerical certification is used. This folder gives a machine-checked proof for one explicit configuration with rational coordinates. No Lean proof for four charges was found, but the search was thin: the registry's public feed covers only the last three days.

## How the proof works

1. `Calculus.lean`: away from the charges, the potential has gradient `grad` and `grad` has derivative `hess`, both written out. If `hess` is injective at a point, the Hessian there is non-degenerate in the formal-conjectures sense.
2. `Contraction.lean`: if the map x ↦ x - A(G(x)) contracts a closed ball into itself, G has a zero in the ball and its derivative there is injective. This is Banach's fixed-point theorem with the mean value inequality.
3. `Bounds.lean`: on a ball of radius ρ about a centre c, `hess` differs from a matrix with rational entries by at most an explicit amount.
4. `Certificate.lean`: `point_certificate` joins 1 to 3. Its hypotheses are inequalities between rational numbers.
5. `Points.lean`: the four charges, 11 centres and the rational data for each. Generated by `gen/gen.py`. Lean checks every inequality with `norm_num`.
6. `Main.lean`: the 11 balls have radius 10⁻⁶ and centres more than 2 × 10⁻⁶ apart, so the 11 points are different.

The approximate balance points that `gen/gen.py` starts from come from `gen/roots.py`, a Newton iteration in 60-digit arithmetic. Lean does not trust them: a wrong centre makes an inequality fail.

## Checks run

| Check | Result |
|---|---|
| Build from an empty build folder, `rm -rf .lake/build && lake build` | [F] succeeded, 18,266 jobs, 1 min 21 s; filtered log in `logs/clean_build_2026-12-13.log` |
| Control: first charge multiplied by 1.0001, certificate regenerated | [F] Lean rejects it at the residual inequality |
| Control: first centre moved by 5 × 10⁻⁶, certificate regenerated | [F] Lean rejects it at the residual inequality |
| The eight lemma statements handed to helper agents, compared with the statements written beforehand | [F] unchanged |
| `gen/gen.py 11` run again from this folder | [F] output byte-identical to `lean/Mw4/Points.lean` |
| Search of the Lean files for `sorry`, `axiom`, `native_decide`, `set_option`, `unsafe`, `instance`, `macro`, `notation` | [F] none, apart from the `#print axioms` lines |

Three helper agents wrote the proofs in `Calculus.lean`, `Contraction.lean` and `Bounds.lean` against statements fixed in advance. Their reports were not relied on: the evidence is the build.

## Not done

- No person has read the Lean statements. A reader should check `Defs.lean` and the last two theorems of `Main.lean`; the rest is checked by Lean.
- The Lean files in this folder are copies of the ones built; `logs/lean_sources.sha256` lists their hashes and a script confirmed the copies are identical. The build was not repeated from this folder, because that needs a fresh Mathlib download.
- No second proof checker (such as lean4checker) was run.
- The two controls fail at one inequality. Controls for the other hypotheses were not run.
- The definitions were compared with one download of the formal-conjectures file. That file can change.

## Rerun

```
cd lean
lake exe cache get      # downloads the Mathlib build, about 5 GB unpacked
lake build              # ends with the two `#print axioms` lines
cd ../gen
python3 roots.py        # needs mpmath
python3 gen.py 11 ../lean/Mw4/Points.lean
```

Lean `v4.36.0`, Mathlib `v4.36.0` (revision `fc4f59e577feb1a4956671bc04ac18aaaf8cd842`), pinned in `lean/lake-manifest.json`.

## Process notes for whoever does the next one

These are about how the work was done, so the time spent here is not spent again.

- **The recipe is general.** Nothing in `Contraction.lean` mentions charges, and `Certificate.lean` and `Bounds.lean` take the number of charges and the sites as data. To certify another finite list of non-degenerate balance points: put the charges and sites in `gen/gen.py`, put approximate roots in `gen/roots11.json` (`gen/roots.py` finds them), run `gen/gen.py N out.lean`, and rebuild. `Main.lean` then needs its count and its pairwise-distance step adjusted. The six files other than `Points.lean` are about 650 lines.
- **What the certificate holds, per point**: a centre rounded to 10 decimal places, a rational approximate inverse of the Hessian there, and rational bounds on distances to the charges. The radius is 10⁻⁶ for every point. Lean checks only inequalities between rationals, with `norm_num`, so the proof term stays small and no `native_decide` is needed.
- **Statements first, proofs second.** The definitions and all lemma statements were written and frozen before any proof. Three helper agents then proved `Calculus.lean`, `Contraction.lean` and `Bounds.lean`, one file each. Afterwards a script compared every statement with the frozen copy. This guards against a helper quietly weakening a statement to make its proof go through.
- **Copy the target's definitions, then diff them by script.** The four definitions are those of the formal-conjectures file, compared by script and pinned by hash. A theorem about a private restatement would not have counted for that project.
- **Negative controls are cheap here.** `MUT=charge` and `MUT=shift` in `gen/gen.py` produce a wrong certificate in seconds, and the build then fails at a named inequality. A certificate generator without such a switch should not be trusted.
- **Build cost.** With the Mathlib cache downloaded, a build from an empty build folder takes 1 min 21 s on 4 cores. The cache is about 5 GB unpacked, which matters in a container with a disk allowance.
- **What cost the most time was not Lean.** The target was chosen from `main` and the November review record, before reading the open pull requests and the key author's own page. Both held the prior work. The order to check sources in is written down in point-charges, `studies/four-charge-degenerate-points/METHODS.md`, section 1.
- **Why "exactly 11" was not attempted in Lean here.** The global exclusion is done outside Lean by [point-charges#40](https://github.com/Foundation-0/point-charges/pull/40), merged 13 December. A Lean version needs a proof that no balance point lies in any of about 34,000 to 37,000 boxes (33,873 and 36,897 are the box counts of the organisation's `indep_count.py` in `org/review/2026-11/science/threads/four-charges-eleven.md`). That is a different certificate (an exclusion test per box) and a much larger proof term. It is listed in the f0 issue on future directions.

## Side result: charges of mixed sign

[F] `scans/` holds a numerical search, by Newton's method from random starts, for configurations with charges of both signs. It can miss balance points, so the counts are what was found.

| Charges | Signs | Random configurations | Counts found |
|---|---|---|---|
| 3 | + + - | 12,000 | 2 in 11,984; 4 in 4; 1 in 12 |
| 4 | + + + - | 3,000 | 3 in 2,981; 5 in 19 |
| 4 | + + - - | 3,000 | 3 in 2,982; 5 in 18 |

[F] For three charges not on a line, every balance point lies in their plane whatever the signs: off the plane the condition forces all three weights q/r³ to vanish. This is a three-line argument, not checked by machine.

[I] Nothing above Maxwell's bound turned up for mixed signs. The four-charge result with positive charges was also invisible to random search, so this says little.

## Next

1. **Follow-on work is in the point-charges repository**, branch `claude/affectionate-rubin-zd0gb9`, folder `studies/four-charge-degenerate-points`, and is discussed in point-charges issues 3 and 5. It maps the degenerate balance points of four charges globally (no route to 13 found) and lists the numbers of charges for which Maxwell's bound is still not known to fail (11 to 40 and 42 for real charges, as of 13 December 2026).
2. **An exact count in Lean for this configuration** would give "the smallest case, with every balance point accounted for"; the count itself is established outside Lean by [point-charges#40](https://github.com/Foundation-0/point-charges/pull/40). The negation of `Conjecture` is already proved in Lean by others from five charges, so this is a smaller prize than this file first claimed.
3. **The record on main is stale.** `org/review/2026-11/science/threads/four-charges-eleven.md` and `growth.md`, and issue 81 before its correction comment, present the four-charge count and the n^(3/2) growth as possibly new. The pull requests that correct this are open, not merged.
