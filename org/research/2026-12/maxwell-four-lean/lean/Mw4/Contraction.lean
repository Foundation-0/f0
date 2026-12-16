import Mw4.Defs

/-! # Existence layer: a zero from a contraction, and operator norms of 3 x 3 matrices -/

namespace Maxwell4

/-- Newton-type existence: if `x ↦ x - A (G x)` contracts the closed ball of radius `ρ` about `c`
into itself, then `G` has a zero there, and its derivative at that zero is injective. -/
theorem exists_zero_of_contraction {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
    [CompleteSpace E] (G : E → E) (H : E → E →L[ℝ] E) (A B : E →L[ℝ] E) (c : E) (ρ κ : ℝ)
    (hρ : 0 ≤ ρ) (hκ0 : 0 ≤ κ) (hκ : κ < 1)
    (hBA : ∀ v, B (A v) = v)
    (hd : ∀ x ∈ Metric.closedBall c ρ, HasFDerivAt G (H x) x)
    (hH : ∀ x ∈ Metric.closedBall c ρ, ‖ContinuousLinearMap.id ℝ E - A.comp (H x)‖ ≤ κ)
    (hres : ‖A (G c)‖ ≤ (1 - κ) * ρ) :
    ∃ x ∈ Metric.closedBall c ρ, G x = 0 ∧ Function.Injective (H x) := by
  have hTd : ∀ x ∈ Metric.closedBall c ρ,
      HasFDerivWithinAt (fun x => x - A (G x)) (ContinuousLinearMap.id ℝ E - A.comp (H x))
        (Metric.closedBall c ρ) x := by
    intro x hx
    have h1 : HasFDerivAt (fun x => A (G x)) (A.comp (H x)) x :=
      A.hasFDerivAt.comp x (hd x hx)
    exact ((hasFDerivAt_id x).sub h1).hasFDerivWithinAt
  have hlip : ∀ x ∈ Metric.closedBall c ρ, ∀ y ∈ Metric.closedBall c ρ,
      ‖(y - A (G y)) - (x - A (G x))‖ ≤ κ * ‖y - x‖ := fun x hx y hy =>
    (convex_closedBall c ρ).norm_image_sub_le_of_norm_hasFDerivWithin_le hTd hH hx hy
  have hc : c ∈ Metric.closedBall c ρ := Metric.mem_closedBall_self hρ
  have hmaps : Set.MapsTo (fun x => x - A (G x)) (Metric.closedBall c ρ)
      (Metric.closedBall c ρ) := by
    intro x hx
    have h1 := hlip c hc x hx
    rw [Metric.mem_closedBall, dist_eq_norm] at hx ⊢
    have h3 : (x - A (G x)) - c = ((x - A (G x)) - (c - A (G c))) + (-(A (G c))) := by abel
    have h4 : κ * ‖x - c‖ ≤ κ * ρ := mul_le_mul_of_nonneg_left hx hκ0
    calc ‖(x - A (G x)) - c‖
        = ‖((x - A (G x)) - (c - A (G c))) + (-(A (G c)))‖ := by rw [h3]
      _ ≤ ‖(x - A (G x)) - (c - A (G c))‖ + ‖-(A (G c))‖ := norm_add_le _ _
      _ ≤ κ * ρ + (1 - κ) * ρ := by rw [norm_neg]; linarith
      _ = ρ := by ring
  have hcontr : ContractingWith (⟨κ, hκ0⟩ : NNReal)
      (hmaps.restrict (fun x => x - A (G x)) (Metric.closedBall c ρ) (Metric.closedBall c ρ)) := by
    refine ⟨by exact_mod_cast hκ, LipschitzWith.of_dist_le_mul ?_⟩
    rintro ⟨x, hx⟩ ⟨y, hy⟩
    simp only [Subtype.dist_eq, Set.MapsTo.val_restrict_apply, dist_eq_norm]
    exact hlip y hy x hx
  obtain ⟨x, hx, hfix, -⟩ := hcontr.exists_fixedPoint' Metric.isClosed_closedBall.isComplete
    hmaps hc (edist_ne_top _ _)
  refine ⟨x, hx, ?_, ?_⟩
  · have h1 : x - A (G x) = x := hfix
    have h2 : A (G x) = 0 := by simpa using h1
    have h3 := hBA (G x)
    rw [h2, map_zero] at h3
    exact h3.symm
  · rw [injective_iff_map_eq_zero]
    intro v hv
    have h1 : (ContinuousLinearMap.id ℝ E - A.comp (H x)) v = v := by simp [hv]
    have h2 := (ContinuousLinearMap.id ℝ E - A.comp (H x)).le_opNorm v
    rw [h1] at h2
    have h3 : ‖ContinuousLinearMap.id ℝ E - A.comp (H x)‖ * ‖v‖ ≤ κ * ‖v‖ :=
      mul_le_mul_of_nonneg_right (hH x hx) (norm_nonneg v)
    have h4 : ‖v‖ ≤ 0 := by nlinarith [norm_nonneg v]
    exact norm_le_zero_iff.mp h4

/-- The operator norm of a 3 x 3 matrix on Euclidean space is at most its Frobenius norm. -/
theorem norm_toEuclideanCLM_le (A : Matrix (Fin 3) (Fin 3) ℝ) (α : ℝ) (hα : 0 ≤ α)
    (h : ∑ i, ∑ j, A i j ^ 2 ≤ α ^ 2) :
    ‖Matrix.toEuclideanCLM (n := Fin 3) (𝕜 := ℝ) A‖ ≤ α := by
  refine ContinuousLinearMap.opNorm_le_bound _ hα (fun v => ?_)
  have hrow : ∀ i, (∑ j, A i j * v.ofLp j) ^ 2 ≤ (∑ j, A i j ^ 2) * (∑ j, v.ofLp j ^ 2) :=
    fun i => Finset.sum_mul_sq_le_sq_mul_sq _ _ _
  have hv : ‖v‖ ^ 2 = ∑ j, v.ofLp j ^ 2 := EuclideanSpace.real_norm_sq_eq v
  have hAv : ‖Matrix.toEuclideanCLM (n := Fin 3) (𝕜 := ℝ) A v‖ ^ 2
      = ∑ i, (∑ j, A i j * v.ofLp j) ^ 2 := by
    rw [EuclideanSpace.real_norm_sq_eq]
    rfl
  have hsq : ‖Matrix.toEuclideanCLM (n := Fin 3) (𝕜 := ℝ) A v‖ ^ 2 ≤ (α * ‖v‖) ^ 2 := by
    rw [hAv, mul_pow, hv]
    calc ∑ i, (∑ j, A i j * v.ofLp j) ^ 2
        ≤ ∑ i, (∑ j, A i j ^ 2) * (∑ j, v.ofLp j ^ 2) := Finset.sum_le_sum (fun i _ => hrow i)
      _ = (∑ i, ∑ j, A i j ^ 2) * (∑ j, v.ofLp j ^ 2) := by rw [Finset.sum_mul]
      _ ≤ α ^ 2 * (∑ j, v.ofLp j ^ 2) :=
          mul_le_mul_of_nonneg_right h (Finset.sum_nonneg (fun j _ => sq_nonneg _))
  exact le_of_sq_le_sq hsq (mul_nonneg hα (norm_nonneg v))

/-- `model` is the operator of the matrix `modelMat`. -/
theorem toEuclideanCLM_modelMat {n : ℕ} (q : Fin n → ℝ) (a : Fin n → E3) (c : E3)
    (t s : Fin n → ℝ) :
    Matrix.toEuclideanCLM (n := Fin 3) (𝕜 := ℝ) (modelMat q a c t s) = model q a c t s := by
  have key : ∀ d : E3, Matrix.toEuclideanCLM (n := Fin 3) (𝕜 := ℝ)
      (Matrix.of fun i k => d.ofLp i * d.ofLp k) = (innerSL ℝ d).smulRight d := by
    intro d
    ext v i
    simp [Matrix.ofLp_toEuclideanCLM, Matrix.mulVec, dotProduct, PiLp.inner_apply,
      Fin.sum_univ_three]
    ring
  simp only [modelMat, model, map_sum, map_add, map_smul, map_one, key]
  rfl

end Maxwell4

#print axioms Maxwell4.exists_zero_of_contraction
#print axioms Maxwell4.norm_toEuclideanCLM_le
#print axioms Maxwell4.toEuclideanCLM_modelMat
