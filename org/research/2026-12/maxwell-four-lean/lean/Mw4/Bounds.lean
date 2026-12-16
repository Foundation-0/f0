import Mw4.Defs

/-! # Bounds layer: how far `hess` and `grad` are from their rational models near a centre -/

namespace Maxwell4

variable {n : ℕ} (q : Fin n → ℝ) (a : Fin n → E3)

private lemma abs_inv_pow_sub_le {lo r hi t e : ℝ} (k : ℕ) (hlo : 0 < lo) (h1 : lo ≤ r)
    (h2 : r ≤ hi) (ha : t - e ≤ 1 / hi ^ k) (hb : 1 / lo ^ k ≤ t + e) :
    |1 / r ^ k - t| ≤ e := by
  have hr : 0 < r := lt_of_lt_of_le hlo h1
  have h3 : 1 / hi ^ k ≤ 1 / r ^ k :=
    one_div_le_one_div_of_le (pow_pos hr k) (pow_le_pow_left₀ hr.le h2 k)
  have h4 : 1 / r ^ k ≤ 1 / lo ^ k :=
    one_div_le_one_div_of_le (pow_pos hlo k) (pow_le_pow_left₀ hlo.le h1 k)
  rw [abs_le]
  constructor <;> linarith

private lemma norm_P (u : E3) : ‖(innerSL ℝ u).smulRight u‖ = ‖u‖ ^ 2 := by
  rw [ContinuousLinearMap.norm_smulRight_apply, innerSL_apply_norm]
  ring

private lemma P_sub (d D : E3) :
    (innerSL ℝ d).smulRight d - (innerSL ℝ D).smulRight D =
      (innerSL ℝ (d - D)).smulRight d + (innerSL ℝ D).smulRight (d - D) := by
  refine ContinuousLinearMap.ext fun v => ?_
  simp [sub_smul, smul_sub]

private lemma hess_term_le (q0 : ℝ) (d D : E3) (ρ t s lo hi e3 e5 : ℝ)
    (hdD : ‖d - D‖ ≤ ρ) (hlo : 0 < lo) (h1 : lo ≤ ‖d‖) (h2 : ‖d‖ ≤ hi)
    (h2' : ‖D‖ ≤ hi) (h3 : |1 / ‖d‖ ^ 3 - t| ≤ e3) (h5 : |1 / ‖d‖ ^ 5 - s| ≤ e5) :
    ‖((-q0 / ‖d‖ ^ 3) • ContinuousLinearMap.id ℝ E3 +
        (3 * q0 / ‖d‖ ^ 5) • ((innerSL ℝ d).smulRight d)) -
      ((-q0 * t) • ContinuousLinearMap.id ℝ E3 +
        (3 * q0 * s) • ((innerSL ℝ D).smulRight D))‖ ≤
      |q0| * (e3 + 3 * (e5 * hi ^ 2 + 2 * hi * ρ / lo ^ 5)) := by
  have hr : 0 < ‖d‖ := lt_of_lt_of_le hlo h1
  have hhi : 0 ≤ hi := le_trans (norm_nonneg _) h2
  have hρ : 0 ≤ ρ := le_trans (norm_nonneg _) hdD
  have he3 : 0 ≤ e3 := le_trans (abs_nonneg _) h3
  have he5 : 0 ≤ e5 := le_trans (abs_nonneg _) h5
  have h4 : 1 / ‖d‖ ^ 5 ≤ 1 / lo ^ 5 :=
    one_div_le_one_div_of_le (pow_pos hlo 5) (pow_le_pow_left₀ hlo.le h1 5)
  have h40 : 0 ≤ 1 / ‖d‖ ^ 5 := by positivity
  have hPD : ‖(innerSL ℝ D).smulRight D‖ ≤ hi ^ 2 := by
    rw [norm_P]
    exact pow_le_pow_left₀ (norm_nonneg _) h2' 2
  have hdiff : ‖(innerSL ℝ d).smulRight d - (innerSL ℝ D).smulRight D‖ ≤ ρ * (2 * hi) := by
    rw [P_sub]
    refine (norm_add_le _ _).trans ?_
    rw [ContinuousLinearMap.norm_smulRight_apply, ContinuousLinearMap.norm_smulRight_apply,
      innerSL_apply_norm, innerSL_apply_norm]
    have e1 : ‖d - D‖ * ‖d‖ ≤ ρ * hi := mul_le_mul hdD h2 (norm_nonneg _) hρ
    have e2 : ‖D‖ * ‖d - D‖ ≤ hi * ρ := mul_le_mul h2' hdD (norm_nonneg _) hhi
    linarith
  have key : ((-q0 / ‖d‖ ^ 3) • ContinuousLinearMap.id ℝ E3 +
        (3 * q0 / ‖d‖ ^ 5) • ((innerSL ℝ d).smulRight d)) -
      ((-q0 * t) • ContinuousLinearMap.id ℝ E3 +
        (3 * q0 * s) • ((innerSL ℝ D).smulRight D)) =
      (-q0 * (1 / ‖d‖ ^ 3 - t)) • ContinuousLinearMap.id ℝ E3 +
        (3 * q0) • ((1 / ‖d‖ ^ 5 - s) • ((innerSL ℝ D).smulRight D) +
          (1 / ‖d‖ ^ 5) • ((innerSL ℝ d).smulRight d - (innerSL ℝ D).smulRight D)) := by
    module
  rw [key]
  have b1 : ‖(-q0 * (1 / ‖d‖ ^ 3 - t)) • ContinuousLinearMap.id ℝ E3‖ ≤ |q0| * e3 := by
    rw [norm_smul, Real.norm_eq_abs, abs_mul, abs_neg]
    calc |q0| * |1 / ‖d‖ ^ 3 - t| * ‖ContinuousLinearMap.id ℝ E3‖
        ≤ |q0| * e3 * 1 :=
          mul_le_mul (mul_le_mul_of_nonneg_left h3 (abs_nonneg _))
            ContinuousLinearMap.norm_id_le (norm_nonneg _) (mul_nonneg (abs_nonneg _) he3)
      _ = |q0| * e3 := mul_one _
  have b2 : ‖(1 / ‖d‖ ^ 5 - s) • ((innerSL ℝ D).smulRight D) +
          (1 / ‖d‖ ^ 5) • ((innerSL ℝ d).smulRight d - (innerSL ℝ D).smulRight D)‖ ≤
      e5 * hi ^ 2 + 1 / lo ^ 5 * (ρ * (2 * hi)) := by
    refine (norm_add_le _ _).trans ?_
    rw [norm_smul, norm_smul, Real.norm_eq_abs, Real.norm_eq_abs, abs_of_nonneg h40]
    have c1 : |1 / ‖d‖ ^ 5 - s| * ‖(innerSL ℝ D).smulRight D‖ ≤ e5 * hi ^ 2 :=
      mul_le_mul h5 hPD (norm_nonneg _) he5
    have c2 : 1 / ‖d‖ ^ 5 * ‖(innerSL ℝ d).smulRight d - (innerSL ℝ D).smulRight D‖ ≤
        1 / lo ^ 5 * (ρ * (2 * hi)) :=
      mul_le_mul h4 hdiff (norm_nonneg _) (by positivity)
    linarith
  have b3 : ‖(3 * q0) • ((1 / ‖d‖ ^ 5 - s) • ((innerSL ℝ D).smulRight D) +
          (1 / ‖d‖ ^ 5) • ((innerSL ℝ d).smulRight d - (innerSL ℝ D).smulRight D))‖ ≤
      3 * |q0| * (e5 * hi ^ 2 + 1 / lo ^ 5 * (ρ * (2 * hi))) := by
    rw [norm_smul, Real.norm_eq_abs, abs_mul, abs_of_pos (by norm_num : (0 : ℝ) < 3)]
    exact mul_le_mul_of_nonneg_left b2 (by positivity)
  calc _ ≤ |q0| * e3 + 3 * |q0| * (e5 * hi ^ 2 + 1 / lo ^ 5 * (ρ * (2 * hi))) :=
        (norm_add_le _ _).trans (add_le_add b1 b3)
    _ = |q0| * (e3 + 3 * (e5 * hi ^ 2 + 2 * hi * ρ / lo ^ 5)) := by ring

/-- On the ball of radius `ρ` about `c`, `hess q a x` is close to `model q a c t s`. -/
theorem hess_sub_model_le (c x : E3) (ρ : ℝ) (t s lo hi e3 e5 : Fin n → ℝ)
    (hx : dist x c ≤ ρ) (hρ : 0 ≤ ρ)
    (hlo : ∀ j, 0 < lo j) (hlo' : ∀ j, lo j + ρ ≤ dist c (a j))
    (hhi : ∀ j, dist c (a j) + ρ ≤ hi j)
    (h3a : ∀ j, t j - e3 j ≤ 1 / hi j ^ 3) (h3b : ∀ j, 1 / lo j ^ 3 ≤ t j + e3 j)
    (h5a : ∀ j, s j - e5 j ≤ 1 / hi j ^ 5) (h5b : ∀ j, 1 / lo j ^ 5 ≤ s j + e5 j) :
    ‖hess q a x - model q a c t s‖ ≤
      ∑ j, |q j| * (e3 j + 3 * (e5 j * hi j ^ 2 + 2 * hi j * ρ / lo j ^ 5)) := by
  unfold hess model
  rw [← Finset.sum_sub_distrib]
  refine (norm_sum_le _ _).trans (Finset.sum_le_sum fun j _ => ?_)
  have hxc : dist c x ≤ ρ := by rw [dist_comm]; exact hx
  have t1 : dist c (a j) ≤ dist c x + dist x (a j) := dist_triangle _ _ _
  have t2 : dist x (a j) ≤ dist x c + dist c (a j) := dist_triangle _ _ _
  have h1 : lo j ≤ dist x (a j) := by linarith [hlo' j]
  have h2 : dist x (a j) ≤ hi j := by linarith [hhi j]
  have h2' : dist c (a j) ≤ hi j := by linarith [hhi j]
  have hdD : ‖(x - a j) - (c - a j)‖ ≤ ρ := by
    rw [sub_sub_sub_cancel_right, ← dist_eq_norm]; exact hx
  have h3 := abs_inv_pow_sub_le 3 (hlo j) h1 h2 (h3a j) (h3b j)
  have h5 := abs_inv_pow_sub_le 5 (hlo j) h1 h2 (h5a j) (h5b j)
  rw [dist_eq_norm] at h1 h2 h2' h3 h5
  rw [dist_eq_norm]
  exact hess_term_le (q j) (x - a j) (c - a j) ρ (t j) (s j) (lo j) (hi j) (e3 j) (e5 j)
    hdD (hlo j) h1 h2 h2' h3 h5

/-- At the centre `c`, `grad q a c` is close to its rational model. -/
theorem grad_sub_model_le (c : E3) (t Rlo Rhi e : Fin n → ℝ)
    (hlo : ∀ j, 0 < Rlo j) (hlo' : ∀ j, Rlo j ≤ dist c (a j)) (hhi : ∀ j, dist c (a j) ≤ Rhi j)
    (ha : ∀ j, t j - e j ≤ 1 / Rhi j ^ 3) (hb : ∀ j, 1 / Rlo j ^ 3 ≤ t j + e j) :
    ‖grad q a c - ∑ j, (-(q j) * t j) • (c - a j)‖ ≤ ∑ j, |q j| * e j * Rhi j := by
  unfold grad
  rw [← Finset.sum_sub_distrib]
  refine (norm_sum_le _ _).trans (Finset.sum_le_sum fun j _ => ?_)
  have h3 := abs_inv_pow_sub_le 3 (hlo j) (hlo' j) (hhi j) (ha j) (hb j)
  have he : 0 ≤ e j := le_trans (abs_nonneg _) h3
  have hR : ‖c - a j‖ ≤ Rhi j := by rw [← dist_eq_norm]; exact hhi j
  have key : (-(q j) / dist c (a j) ^ 3) • (c - a j) - (-(q j) * t j) • (c - a j) =
      (-(q j) * (1 / dist c (a j) ^ 3 - t j)) • (c - a j) := by
    module
  rw [key, norm_smul, Real.norm_eq_abs, abs_mul, abs_neg]
  exact mul_le_mul (mul_le_mul_of_nonneg_left h3 (abs_nonneg _)) hR (norm_nonneg _)
    (mul_nonneg (abs_nonneg _) he)

end Maxwell4

#print axioms Maxwell4.hess_sub_model_le
#print axioms Maxwell4.grad_sub_model_le
