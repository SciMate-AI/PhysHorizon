module

public import PhysHorizon.Newton
public import Mathlib.Analysis.SpecialFunctions.Log.Deriv
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.OpenSystems
noncomputable section
open PhysHorizon.Newton

/-- A material boundary specifies the signed mass flux and inertial velocity
of transferred mass. Momentum balance is a physical law, not an axiom. -/
structure VariableMass (n : ℕ) where
  motion : Motion n
  mass : ℝ → ℝ
  flux : ℝ → ℝ
  transferVelocity : ℝ → Vec n
  mass_derivative : ∀ t, HasDerivAt mass (flux t) t

def MomentumBalance {n} (s : VariableMass n) (force : ℝ → Vec n) (D : Set ℝ) : Prop :=
  ∀ t ∈ D, ∀ i, HasDerivAt (fun u => s.mass u*s.motion.velocity u i)
    (force t i+s.flux t*s.transferVelocity t i) t

theorem rocket_equation {n} (s : VariableMass n) (force : ℝ → Vec n) (D : Set ℝ) :
    MomentumBalance s force D ↔ ∀ t ∈ D, ∀ i,
      s.mass t*s.motion.acceleration t i=force t i+
        s.flux t*(s.transferVelocity t i-s.motion.velocity t i) := by
  constructor
  · intro h t ht i
    have hh := ((s.mass_derivative t).mul (s.motion.velocity_derivative t i)).unique (h t ht i)
    nlinarith
  · intro h t ht i
    convert (s.mass_derivative t).mul (s.motion.velocity_derivative t i) using 1
    have hh := h t ht i
    nlinarith

/-- Relative exhaust speed c>0 is a parameter of the selected model. -/
theorem tsiolkovsky_derivative (mass flux v a : ℝ → ℝ) (c : ℝ) (t : ℝ)
    (hm : 0<mass t) (dm : HasDerivAt mass (flux t) t) (dv : HasDerivAt v (a t) t)
    (law : mass t*a t= -c*flux t) :
    HasDerivAt (fun u => v u+c*Real.log (mass u)) 0 t := by
  convert dv.add ((dm.log (ne_of_gt hm)).const_mul c) using 1
  field_simp [ne_of_gt hm]
  <;> nlinarith [law]

theorem tsiolkovsky (mass flux v a : ℝ → ℝ) (c : ℝ) (t0 t1 : ℝ)
    (positive : ∀ t ∈ Set.Icc t0 t1, 0<mass t)
    (dm : ∀ t, HasDerivAt mass (flux t) t) (dv : ∀ t, HasDerivAt v (a t) t)
    (law : ∀ t ∈ Set.Icc t0 t1, mass t*a t= -c*flux t) :
    ∀ t ∈ Set.Icc t0 t1, v t-v t0=c*Real.log (mass t0/mass t) := by
  intro t ht
  have hd (u : ℝ) (hu : u ∈ Set.Icc t0 t1) :=
    tsiolkovsky_derivative mass flux v a c u (positive u hu) (dm u) (dv u) (law u hu)
  have h := constant_of_has_deriv_right_zero
    (fun u hu => (hd u hu).continuousAt.continuousWithinAt)
    (fun u hu => (hd u ⟨hu.1,hu.2.le⟩).hasDerivWithinAt) t ht
  rw [Real.log_div (ne_of_gt (positive t0 ⟨le_rfl,ht.1.trans ht.2⟩)) (ne_of_gt (positive t ht))]
  linarith

end
end PhysHorizon.OpenSystems
