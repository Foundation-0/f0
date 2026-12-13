import Mw4.Points

/-! # Four point charges with at least eleven non-degenerate equilibria

Maxwell's bound for four charges is `(4 - 1) ^ 2 = 9`. -/

namespace Maxwell4

/-- If each of `m` balls of radius `ρ` holds a point of `S` and the centres are pairwise more
than `2 ρ` apart, then `S` has at least `m` points. -/
theorem encard_ge_of_separated {S : Set E3} {m : ℕ} (c : Fin m → E3) (ρ : ℝ)
    (hex : ∀ i, ∃ x ∈ Metric.closedBall (c i) ρ, x ∈ S)
    (hsep : ∀ i j, i < j → 2 * ρ < dist (c i) (c j)) : (m : ℕ∞) ≤ S.encard := by
  choose f hfball hfS using hex
  have hne : ∀ i j, i < j → f i ≠ f j := by
    intro i j hij heq
    have h1 : dist (f i) (c i) ≤ ρ := Metric.mem_closedBall.mp (hfball i)
    have h2 : dist (f j) (c j) ≤ ρ := Metric.mem_closedBall.mp (hfball j)
    have h3 : dist (c i) (c j) ≤ dist (c i) (f i) + dist (f i) (c j) := dist_triangle _ _ _
    have h1' : dist (c i) (f i) ≤ ρ := by rw [dist_comm]; exact h1
    have h2' : dist (f i) (c j) ≤ ρ := by rw [heq]; exact h2
    linarith [hsep i j hij]
  have hinj : Function.Injective f := by
    intro i j heq
    by_contra hij
    rcases lt_or_gt_of_ne hij with h | h
    · exact hne i j h heq
    · exact hne j i h heq.symm
  have hsub : ((Finset.univ.image f : Finset E3) : Set E3) ⊆ S := by
    intro x hx
    simp only [Finset.coe_image, Finset.coe_univ, Set.image_univ, Set.mem_range] at hx
    obtain ⟨i, rfl⟩ := hx
    exact hfS i
  calc (m : ℕ∞) = ((Finset.univ.image f : Finset E3).card : ℕ∞) := by
        rw [Finset.card_image_of_injective _ hinj, Finset.card_univ, Fintype.card_fin]
    _ = ((Finset.univ.image f : Finset E3) : Set E3).encard :=
        (Set.encard_coe_eq_coe_finsetCard _).symm
    _ ≤ S.encard := Set.encard_le_encard hsub

/-- The eleven centres. -/
noncomputable def c11 : Fin 11 → E3 := ![c0, c1, c2, c3, c4, c5, c6, c7, c8, c9, c10]

theorem c11_separated : ∀ i j, i < j → 2 * rho4 < dist (c11 i) (c11 j) := by
  intro i j hij
  fin_cases i <;> fin_cases j <;> first
    | (exfalso; revert hij; decide)
    | (refine lt_dist_of_sq _ _ _ (by norm_num [rho4]) ?_
       norm_num [c11, c0, c1, c2, c3, c4, c5, c6, c7, c8, c9, c10, rho4])

/-- The configuration `n4_eleven_short` has at least eleven non-degenerate equilibria. -/
theorem eleven_le_encard : 11 ≤ (nondegenerateEquilibria q4 a4).encard := by
  have h := encard_ge_of_separated (S := nondegenerateEquilibria q4 a4) c11 rho4 (by
    intro i
    fin_cases i
    · exact pt0
    · exact pt1
    · exact pt2
    · exact pt3
    · exact pt4
    · exact pt5
    · exact pt6
    · exact pt7
    · exact pt8
    · exact pt9
    · exact pt10) c11_separated
  exact_mod_cast h

theorem q4_pos : ∀ j, 0 < q4 j := by
  intro j; fin_cases j <;> norm_num [q4]

theorem a4_injective : Function.Injective a4 := by
  intro i j h
  have h0 := congrArg (fun v : E3 => v.ofLp 0) h
  fin_cases i <;> fin_cases j <;> first
    | rfl
    | (exfalso; norm_num [a4] at h0)

/-- **Four positive point charges with at least eleven non-degenerate equilibria.**
Maxwell's bound for four charges is nine. The statement uses the definitions of
`FormalConjectures/Arxiv/2607.27197/MaxwellConjecture.lean`, copied in `Mw4/Defs.lean`. -/
theorem four_charges_eleven :
    ∃ (q : Fin 4 → ℝ) (a : Fin 4 → EuclideanSpace ℝ (Fin 3)), Function.Injective a ∧
      (∀ j, 0 < q j) ∧ 11 ≤ (nondegenerateEquilibria q a).encard :=
  ⟨q4, a4, a4_injective, q4_pos, eleven_le_encard⟩

/-- The same, set against Maxwell's bound `(n - 1) ^ 2` with `n = 4`. -/
theorem four_charges_exceed_maxwell_bound :
    ∃ (q : Fin 4 → ℝ) (a : Fin 4 → EuclideanSpace ℝ (Fin 3)), Function.Injective a ∧
      (∀ j, 0 < q j) ∧ (((4 - 1) ^ 2 : ℕ) : ℕ∞) < (nondegenerateEquilibria q a).encard := by
  refine ⟨q4, a4, a4_injective, q4_pos, lt_of_lt_of_le ?_ eleven_le_encard⟩
  norm_num

end Maxwell4

#print axioms Maxwell4.four_charges_eleven
#print axioms Maxwell4.four_charges_exceed_maxwell_bound
