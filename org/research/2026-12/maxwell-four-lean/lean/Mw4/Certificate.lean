import Mw4.Calculus
import Mw4.Contraction
import Mw4.Bounds

/-! # One certificate, one balance point

`point_certificate` turns a finite list of inequalities between real numbers into the existence of
a non-degenerate equilibrium in a small ball. Every hypothesis is a closed statement about
rational numbers once the data are rational, except the two about `dist`, which
`dist_bounds` reduces to rational inequalities. -/

open scoped Gradient

namespace Maxwell4

/-- Distance in `E3` between two bounds, from the sum of squared coordinate differences. -/
theorem dist_bounds (c p : E3) (lo hi : ℝ) (_hlo : 0 ≤ lo) (hhi : 0 ≤ hi)
    (h1 : lo ^ 2 ≤ (c.ofLp 0 - p.ofLp 0) ^ 2 + (c.ofLp 1 - p.ofLp 1) ^ 2 +
      (c.ofLp 2 - p.ofLp 2) ^ 2)
    (h2 : (c.ofLp 0 - p.ofLp 0) ^ 2 + (c.ofLp 1 - p.ofLp 1) ^ 2 +
      (c.ofLp 2 - p.ofLp 2) ^ 2 ≤ hi ^ 2) :
    lo ≤ dist c p ∧ dist c p ≤ hi := by
  have hd : dist c p = √((c.ofLp 0 - p.ofLp 0) ^ 2 + (c.ofLp 1 - p.ofLp 1) ^ 2 +
      (c.ofLp 2 - p.ofLp 2) ^ 2) := by
    rw [EuclideanSpace.dist_eq]
    simp [Fin.sum_univ_three, Real.dist_eq, sq_abs]
  rw [hd]
  exact ⟨Real.le_sqrt_of_sq_le h1, Real.sqrt_le_iff.mpr ⟨hhi, h2⟩⟩

theorem dist_eq_sqrt (c p : E3) : dist c p = √((c.ofLp 0 - p.ofLp 0) ^ 2 +
    (c.ofLp 1 - p.ofLp 1) ^ 2 + (c.ofLp 2 - p.ofLp 2) ^ 2) := by
  rw [EuclideanSpace.dist_eq]
  simp [Fin.sum_univ_three, Real.dist_eq, sq_abs]

theorem le_dist_of_sq (c p : E3) (lo : ℝ)
    (h1 : lo ^ 2 ≤ (c.ofLp 0 - p.ofLp 0) ^ 2 + (c.ofLp 1 - p.ofLp 1) ^ 2 +
      (c.ofLp 2 - p.ofLp 2) ^ 2) : lo ≤ dist c p := by
  rw [dist_eq_sqrt]
  exact Real.le_sqrt_of_sq_le h1

theorem dist_le_of_sq (c p : E3) (hi : ℝ) (hhi : 0 ≤ hi)
    (h2 : (c.ofLp 0 - p.ofLp 0) ^ 2 + (c.ofLp 1 - p.ofLp 1) ^ 2 +
      (c.ofLp 2 - p.ofLp 2) ^ 2 ≤ hi ^ 2) : dist c p ≤ hi := by
  rw [dist_eq_sqrt]
  exact Real.sqrt_le_iff.mpr ⟨hhi, h2⟩

/-- Two points are further apart than `d` when the squared distance exceeds `d ^ 2`. -/
theorem lt_dist_of_sq (c p : E3) (d : ℝ) (_hd : 0 ≤ d)
    (h : d ^ 2 < (c.ofLp 0 - p.ofLp 0) ^ 2 + (c.ofLp 1 - p.ofLp 1) ^ 2 +
      (c.ofLp 2 - p.ofLp 2) ^ 2) : d < dist c p := by
  rw [dist_eq_sqrt]
  exact Real.lt_sqrt_of_sq_lt h

/-- Norm of a vector of `E3` from its coordinates. -/
theorem norm_le_of_sq (v : E3) (γ : ℝ) (hγ : 0 ≤ γ)
    (h : v.ofLp 0 ^ 2 + v.ofLp 1 ^ 2 + v.ofLp 2 ^ 2 ≤ γ ^ 2) : ‖v‖ ≤ γ := by
  rw [EuclideanSpace.norm_eq]
  simp only [Fin.sum_univ_three, Real.norm_eq_abs, sq_abs]
  exact Real.sqrt_le_iff.mpr ⟨hγ, h⟩

theorem point_certificate (q : Fin 4 → ℝ) (a : Fin 4 → E3) (c : E3) (ρ : ℝ)
    (Amat : Matrix (Fin 3) (Fin 3) ℝ) (α Eb γ : ℝ) (t s Rlo Rhi ec e3 e5 : Fin 4 → ℝ)
    (hρ : 0 < ρ)
    (hRlo : ∀ j, ρ < Rlo j)
    (hd1 : ∀ j, Rlo j ≤ dist c (a j)) (hd2 : ∀ j, dist c (a j) ≤ Rhi j)
    (hc3a : ∀ j, t j - ec j ≤ 1 / Rhi j ^ 3) (hc3b : ∀ j, 1 / Rlo j ^ 3 ≤ t j + ec j)
    (h3a : ∀ j, t j - e3 j ≤ 1 / (Rhi j + ρ) ^ 3)
    (h3b : ∀ j, 1 / (Rlo j - ρ) ^ 3 ≤ t j + e3 j)
    (h5a : ∀ j, s j - e5 j ≤ 1 / (Rhi j + ρ) ^ 5)
    (h5b : ∀ j, 1 / (Rlo j - ρ) ^ 5 ≤ s j + e5 j)
    (hE : ∑ j, |q j| * (e3 j + 3 * (e5 j * (Rhi j + ρ) ^ 2 +
      2 * (Rhi j + ρ) * ρ / (Rlo j - ρ) ^ 5)) ≤ Eb)
    (hBA : modelMat q a c t s * Amat = 1)
    (hα0 : 0 ≤ α) (hα : ∑ i, ∑ j, Amat i j ^ 2 ≤ α ^ 2)
    (hκ : α * Eb ≤ 1 / 2)
    (hg : ‖∑ j, (-(q j) * t j) • (c - a j)‖ ≤ γ)
    (hres : α * (γ + ∑ j, |q j| * ec j * Rhi j) ≤ ρ / 2) :
    ∃ x ∈ Metric.closedBall c ρ, x ∈ nondegenerateEquilibria q a := by
  set A : E3 →L[ℝ] E3 := Matrix.toEuclideanCLM (n := Fin 3) (𝕜 := ℝ) Amat with hA
  set B : E3 →L[ℝ] E3 := model q a c t s with hB
  have hBmat : Matrix.toEuclideanCLM (n := Fin 3) (𝕜 := ℝ) (modelMat q a c t s) = B :=
    toEuclideanCLM_modelMat q a c t s
  have hAB : Amat * modelMat q a c t s = 1 := mul_eq_one_comm.mp hBA
  have hBAop : B * A = 1 := by
    rw [← hBmat, hA, ← map_mul, hBA, map_one]
  have hABop : A * B = 1 := by
    rw [← hBmat, hA, ← map_mul, hAB, map_one]
  have hAnorm : ‖A‖ ≤ α := norm_toEuclideanCLM_le Amat α hα0 hα
  have hfar : ∀ x ∈ Metric.closedBall c ρ, x ∉ Set.range a := by
    rintro x hx ⟨j, rfl⟩
    have h1 : dist c (a j) ≤ ρ := by rw [dist_comm]; exact Metric.mem_closedBall.mp hx
    linarith [hd1 j, hRlo j]
  have hH : ∀ x ∈ Metric.closedBall c ρ,
      ‖ContinuousLinearMap.id ℝ E3 - A.comp (hess q a x)‖ ≤ 1 / 2 := by
    intro x hx
    have hrew : ContinuousLinearMap.id ℝ E3 - A.comp (hess q a x) = A * (B - hess q a x) := by
      rw [mul_sub, hABop]; rfl
    rw [hrew]
    have hbound : ‖hess q a x - B‖ ≤ Eb := by
      refine le_trans (hess_sub_model_le q a c x ρ t s (fun j => Rlo j - ρ) (fun j => Rhi j + ρ)
        e3 e5 (Metric.mem_closedBall.mp hx) hρ.le (fun j => by linarith [hRlo j])
        (fun j => by linarith [hd1 j]) (fun j => by linarith [hd2 j]) h3a h3b h5a h5b) hE
    have hbound' : ‖B - hess q a x‖ ≤ Eb := by rwa [norm_sub_rev]
    calc ‖A * (B - hess q a x)‖ ≤ ‖A‖ * ‖B - hess q a x‖ := norm_mul_le _ _
      _ ≤ α * Eb := mul_le_mul hAnorm hbound' (norm_nonneg _) hα0
      _ ≤ 1 / 2 := hκ
  have hgrad : ‖grad q a c‖ ≤ γ + ∑ j, |q j| * ec j * Rhi j := by
    have h1 := grad_sub_model_le q a c t Rlo Rhi ec (fun j => by linarith [hRlo j]) hd1 hd2
      hc3a hc3b
    calc ‖grad q a c‖ = ‖(∑ j, (-(q j) * t j) • (c - a j)) +
          (grad q a c - ∑ j, (-(q j) * t j) • (c - a j))‖ := by congr 1; abel
      _ ≤ ‖∑ j, (-(q j) * t j) • (c - a j)‖ +
          ‖grad q a c - ∑ j, (-(q j) * t j) • (c - a j)‖ := norm_add_le _ _
      _ ≤ γ + ∑ j, |q j| * ec j * Rhi j := add_le_add hg h1
  have hres' : ‖A (grad q a c)‖ ≤ (1 - 1 / 2) * ρ := by
    calc ‖A (grad q a c)‖ ≤ ‖A‖ * ‖grad q a c‖ := A.le_opNorm _
      _ ≤ α * (γ + ∑ j, |q j| * ec j * Rhi j) := mul_le_mul hAnorm hgrad (norm_nonneg _) hα0
      _ ≤ ρ / 2 := hres
      _ = (1 - 1 / 2) * ρ := by ring
  have hBAv : ∀ v, B (A v) = v := by
    intro v
    have := congrArg (fun L : E3 →L[ℝ] E3 => L v) hBAop
    simpa using this
  obtain ⟨x, hxball, hzero, hinj⟩ := exists_zero_of_contraction (grad q a) (hess q a) A B c ρ
    (1 / 2) hρ.le (by norm_num) (by norm_num) hBAv
    (fun x hx => hasFDerivAt_grad q a (hfar x hx)) hH hres'
  refine ⟨x, hxball, ⟨hfar x hxball, ?_⟩, nondegenerate_of_injective q a (hfar x hxball) hinj⟩
  rw [(hasGradientAt_potential q a (hfar x hxball)).gradient]
  exact hzero

end Maxwell4
