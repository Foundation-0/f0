import Mathlib

/-!
# Maxwell's conjecture for four point charges: definitions

`potential`, `HasNondegenerateHessianAt`, `equilibria` and `nondegenerateEquilibria` are copied
word for word from `FormalConjectures/Arxiv/2607.27197/MaxwellConjecture.lean`
(google-deepmind/formal-conjectures, Apache 2.0), so that the final theorem speaks about the same
objects. `grad`, `hess` and `model` are ours.
-/

open scoped Gradient

namespace Maxwell4

abbrev E3 := EuclideanSpace ℝ (Fin 3)

/-- The Coulomb potential `V(x) = ∑ j, q j / ‖x - a j‖`. (formal-conjectures) -/
noncomputable def potential {n : ℕ} (q : Fin n → ℝ) (a : Fin n → EuclideanSpace ℝ (Fin 3)) :
    EuclideanSpace ℝ (Fin 3) → ℝ :=
  fun x => ∑ j, q j / dist x (a j)

/-- The Hessian of `V` at `x` is non-singular. (formal-conjectures) -/
def HasNondegenerateHessianAt (V : EuclideanSpace ℝ (Fin 3) → ℝ)
    (x : EuclideanSpace ℝ (Fin 3)) : Prop :=
  ∀ v ≠ 0, ∃ w, iteratedFDeriv ℝ 2 V x ![v, w] ≠ 0

/-- The equilibria: critical points of the potential away from the charges. (formal-conjectures) -/
def equilibria {n : ℕ} (q : Fin n → ℝ) (a : Fin n → EuclideanSpace ℝ (Fin 3)) :
    Set (EuclideanSpace ℝ (Fin 3)) :=
  {x | x ∉ Set.range a ∧ ∇ (potential q a) x = 0}

/-- The equilibria at which the Hessian is non-singular. (formal-conjectures) -/
def nondegenerateEquilibria {n : ℕ} (q : Fin n → ℝ) (a : Fin n → EuclideanSpace ℝ (Fin 3)) :
    Set (EuclideanSpace ℝ (Fin 3)) :=
  {x ∈ equilibria q a | HasNondegenerateHessianAt (potential q a) x}

/-- The gradient of the potential, written out. -/
noncomputable def grad {n : ℕ} (q : Fin n → ℝ) (a : Fin n → E3) (x : E3) : E3 :=
  ∑ j, (-(q j) / dist x (a j) ^ 3) • (x - a j)

/-- The derivative of `grad`, written out: the Hessian of the potential as an operator. -/
noncomputable def hess {n : ℕ} (q : Fin n → ℝ) (a : Fin n → E3) (x : E3) : E3 →L[ℝ] E3 :=
  ∑ j, ((-(q j) / dist x (a j) ^ 3) • ContinuousLinearMap.id ℝ E3 +
    (3 * q j / dist x (a j) ^ 5) • ((innerSL ℝ (x - a j)).smulRight (x - a j)))

/-- The Hessian at a centre `c` with `1 / dist ^ 3` and `1 / dist ^ 5` replaced by given numbers
`t j` and `s j`. For rational `c`, `a`, `q`, `t`, `s` this is an operator with rational matrix. -/
noncomputable def model {n : ℕ} (q : Fin n → ℝ) (a : Fin n → E3) (c : E3) (t s : Fin n → ℝ) :
    E3 →L[ℝ] E3 :=
  ∑ j, ((-(q j) * t j) • ContinuousLinearMap.id ℝ E3 +
    (3 * q j * s j) • ((innerSL ℝ (c - a j)).smulRight (c - a j)))

/-- The matrix of `model`. -/
noncomputable def modelMat {n : ℕ} (q : Fin n → ℝ) (a : Fin n → E3) (c : E3) (t s : Fin n → ℝ) :
    Matrix (Fin 3) (Fin 3) ℝ :=
  ∑ j, ((-(q j) * t j) • (1 : Matrix (Fin 3) (Fin 3) ℝ) +
    (3 * q j * s j) • Matrix.of fun i k => (c - a j).ofLp i * (c - a j).ofLp k)

end Maxwell4
