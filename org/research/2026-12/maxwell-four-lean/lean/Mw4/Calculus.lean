import Mw4.Defs

/-! # Calculus layer: the gradient and Hessian of the Coulomb potential -/

open scoped Gradient

namespace Maxwell4

variable {n : ℕ} (q : Fin n → ℝ) (a : Fin n → E3)

/-- Away from `c`, the derivative of `y ↦ ‖y - c‖`. -/
theorem hasFDerivAt_norm_sub {x c : E3} (h : x ≠ c) :
    HasFDerivAt (fun y : E3 => ‖y - c‖) (‖x - c‖⁻¹ • innerSL ℝ (x - c)) x := by
  have hne : ‖x - c‖ ≠ 0 := norm_ne_zero_iff.mpr (sub_ne_zero.mpr h)
  have h1 : HasFDerivAt (fun y : E3 => ‖y - c‖ ^ 2) (2 • (innerSL ℝ (x - c)).comp
      (ContinuousLinearMap.id ℝ E3)) x :=
    ((hasFDerivAt_id x).sub_const c).norm_sq
  have h2 := h1.sqrt (pow_ne_zero 2 hne)
  have h3 : (fun y : E3 => √(‖y - c‖ ^ 2)) = fun y : E3 => ‖y - c‖ := by
    funext y
    exact Real.sqrt_sq (norm_nonneg _)
  rw [h3] at h2
  convert h2 using 1
  refine ContinuousLinearMap.ext fun v => ?_
  simp only [smul_apply, ContinuousLinearMap.comp_apply,
    ContinuousLinearMap.id_apply, Real.sqrt_sq (norm_nonneg (x - c)), smul_eq_mul, nsmul_eq_mul]
  field_simp
  push_cast
  ring

/-- One term of the potential. -/
theorem hasFDerivAt_term (r : ℝ) {x c : E3} (h : x ≠ c) :
    HasFDerivAt (fun y : E3 => r / dist y c)
      (innerSL ℝ ((-r / dist x c ^ 3) • (x - c))) x := by
  have hne : ‖x - c‖ ≠ 0 := norm_ne_zero_iff.mpr (sub_ne_zero.mpr h)
  have hg : HasDerivAt (fun t : ℝ => r / t) (-r / ‖x - c‖ ^ 2) ‖x - c‖ := by
    have := (hasDerivAt_inv hne).const_mul r
    convert this using 1
    · funext t; rw [div_eq_mul_inv]
    · field_simp
  have h0 := hg.comp_hasFDerivAt x (hasFDerivAt_norm_sub h)
  have key : HasFDerivAt (fun y : E3 => r / ‖y - c‖) _ x := h0
  simp only [dist_eq_norm]
  refine key.congr_fderiv (ContinuousLinearMap.ext fun v => ?_)
  simp only [innerSL_apply_apply, inner_smul_left, smul_apply, smul_eq_mul,
    RCLike.conj_to_real]
  field_simp

/-- One term of the gradient. -/
theorem hasFDerivAt_gradTerm (r : ℝ) {x c : E3} (h : x ≠ c) :
    HasFDerivAt (fun y : E3 => (-r / dist y c ^ 3) • (y - c))
      ((-r / dist x c ^ 3) • ContinuousLinearMap.id ℝ E3 +
        (3 * r / dist x c ^ 5) • ((innerSL ℝ (x - c)).smulRight (x - c))) x := by
  have hne : ‖x - c‖ ≠ 0 := norm_ne_zero_iff.mpr (sub_ne_zero.mpr h)
  have hg : HasDerivAt (fun t : ℝ => -r / t ^ 3) (3 * r / ‖x - c‖ ^ 4) ‖x - c‖ := by
    have := ((hasDerivAt_pow 3 ‖x - c‖).inv (pow_ne_zero 3 hne)).const_mul (-r)
    convert this using 1
    · funext t; simp [div_eq_mul_inv]
    · field_simp
      push_cast
      ring
  have h0 := hg.comp_hasFDerivAt x (hasFDerivAt_norm_sub h)
  have h1 : HasFDerivAt (fun y : E3 => -r / ‖y - c‖ ^ 3) _ x := h0
  have key : HasFDerivAt (fun y : E3 => (-r / ‖y - c‖ ^ 3) • (y - c)) _ x :=
    h1.fun_smul ((hasFDerivAt_id x).sub_const c)
  simp only [dist_eq_norm]
  refine key.congr_fderiv (ContinuousLinearMap.ext fun v => ?_)
  simp only [add_apply, smul_apply,
    ContinuousLinearMap.smulRight_apply, ContinuousLinearMap.id_apply, innerSL_apply_apply,
    smul_eq_mul, smul_smul]
  congr 2
  field_simp

/-- Away from the charges, `grad q a x` is the gradient of the potential. -/
theorem hasGradientAt_potential {x : E3} (hx : x ∉ Set.range a) :
    HasGradientAt (potential q a) (grad q a x) x := by
  have hne : ∀ j, x ≠ a j := fun j h => hx ⟨j, h.symm⟩
  rw [hasGradientAt_iff_hasFDerivAt]
  have h : HasFDerivAt (potential q a) _ x :=
    HasFDerivAt.fun_sum (u := Finset.univ) fun j _ => hasFDerivAt_term (q j) (hne j)
  refine h.congr_fderiv (ContinuousLinearMap.ext fun v => ?_)
  simp [grad]

/-- Away from the charges, `hess q a x` is the derivative of `grad q a`. -/
theorem hasFDerivAt_grad {x : E3} (hx : x ∉ Set.range a) :
    HasFDerivAt (grad q a) (hess q a x) x := by
  have hne : ∀ j, x ≠ a j := fun j h => hx ⟨j, h.symm⟩
  exact HasFDerivAt.fun_sum (u := Finset.univ) fun j _ => hasFDerivAt_gradTerm (q j) (hne j)

/-- If `hess q a x` is injective, the Hessian of the potential at `x` is non-degenerate in the
sense of formal-conjectures. -/
theorem nondegenerate_of_injective {x : E3} (hx : x ∉ Set.range a)
    (hinj : Function.Injective (hess q a x)) :
    HasNondegenerateHessianAt (potential q a) x := by
  have hopen : IsOpen (Set.range a)ᶜ := (Set.finite_range a).isClosed.isOpen_compl
  have hev : fderiv ℝ (potential q a) =ᶠ[nhds x] fun y => innerSL ℝ (grad q a y) := by
    filter_upwards [hopen.mem_nhds hx] with y hy
    exact ((hasGradientAt_iff_hasFDerivAt.mp (hasGradientAt_potential q a hy)).fderiv)
  have hd : HasFDerivAt (fun y => innerSL ℝ (grad q a y))
      ((innerSL ℝ (E := E3)).comp (hess q a x)) x :=
    (innerSL ℝ (E := E3)).hasFDerivAt.comp x (hasFDerivAt_grad q a hx)
  have hfd : fderiv ℝ (fderiv ℝ (potential q a)) x = (innerSL ℝ (E := E3)).comp (hess q a x) := by
    rw [hev.fderiv_eq]
    exact hd.fderiv
  intro v hv
  refine ⟨hess q a x v, ?_⟩
  rw [iteratedFDeriv_two_apply, hfd]
  have hw : hess q a x v ≠ 0 := fun h0 => hv (hinj (by rw [h0, map_zero]))
  simpa using hw

end Maxwell4

#print axioms Maxwell4.hasGradientAt_potential
#print axioms Maxwell4.hasFDerivAt_grad
#print axioms Maxwell4.nondegenerate_of_injective
