module

public import PhysHorizon.Mechanics
public import PhysHorizon.Oscillations

/-! Undamped forced oscillation: the resonant denominator is a domain
condition, and resonance has its own actual secular trajectory. -/

set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.Resonance
noncomputable section
open PhysHorizon.Newton PhysHorizon.Mechanics

def secular (A w : ℝ) : Motion 1 where
  position t _ := A*t*Real.sin (w*t)
  velocity t _ := A*Real.sin (w*t)+A*w*t*Real.cos (w*t)
  acceleration t _ := 2*A*w*Real.cos (w*t)-A*w^2*t*Real.sin (w*t)
  position_derivative t _ := by
    have hs := (Real.hasDerivAt_sin (w*t)).comp t ((hasDerivAt_id t).const_mul w)
    convert ((hasDerivAt_id t).const_mul A).mul hs using 1
    · funext s
      rfl
    · simp only [id_eq,Function.comp_def]
      ring
  velocity_derivative t _ := by
    have hs := (Real.hasDerivAt_sin (w*t)).comp t ((hasDerivAt_id t).const_mul w)
    have hc := (Real.hasDerivAt_cos (w*t)).comp t ((hasDerivAt_id t).const_mul w)
    convert (hs.const_mul A).add (((hasDerivAt_id t).const_mul (A*w)).mul hc) using 1
    · funext s
      rfl
    · simp only [id_eq,Function.comp_def]
      ring

theorem secular_equation (A w t : ℝ) :
    (secular A w).acceleration t 0+w^2*(secular A w).position t 0=
      2*A*w*Real.cos (w*t) := by
  dsimp [secular]
  ring

theorem resonant_law (m w force : ℝ) (mass : m ≠ 0) (frequency : w ≠ 0) :
    SecondLaw m (secular (force/(2*m*w)) w)
      (fun t _ => -m*w^2*(secular (force/(2*m*w)) w).position t 0+force*Real.cos (w*t)) := by
  intro t i
  dsimp [secular]
  field_simp
  <;> ring

theorem resonant_initial (A w : ℝ) :
    (secular A w).position 0=0 ∧ (secular A w).velocity 0=0 := by
  constructor <;> ext i <;> simp [secular]

def Forced (w nu F : ℝ) (q : Motion 1) : Prop :=
  ∀ t, q.acceleration t 0+w^2*q.position t 0=F*Real.cos (nu*t)

def nonresonant (w nu F : ℝ) : Motion 1 :=
  PhysHorizon.Oscillations.superposition
    (![harmonic nu (![F/(w^2-nu^2)]:Vec 1) 0,
      harmonic w (![-F/(w^2-nu^2)]:Vec 1) 0]:Fin 2 → Motion 1)

theorem nonresonant_law (w nu F : ℝ) (gap : w^2-nu^2 ≠ 0) :
    Forced w nu F (nonresonant w nu F) := by
  intro t
  simp [nonresonant,Forced,PhysHorizon.Oscillations.superposition,harmonic,Fin.sum_univ_succ]
  field_simp
  <;> ring

theorem nonresonant_initial (w nu F : ℝ) :
    (nonresonant w nu F).position 0=0 ∧ (nonresonant w nu F).velocity 0=0 := by
  constructor <;> ext i <;> fin_cases i <;>
    simp [nonresonant,PhysHorizon.Oscillations.superposition,harmonic,Fin.sum_univ_succ]
  <;> ring

theorem forced_unique (w nu F : ℝ) (positive : 0<w) (q r : Motion 1)
    (qlaw : Forced w nu F q) (rlaw : Forced w nu F r)
    (position : q.position 0=r.position 0) (velocity : q.velocity 0=r.velocity 0) :
    ∀ T, ∀ t ∈ Set.Icc 0 T, q.position t=r.position t ∧ q.velocity t=r.velocity t := by
  let difference := PhysHorizon.Frames.relativeDifference q r
  let zero : Motion 1 := harmonic w 0 0
  have lawD : Hooke 1 (w^2) difference := by
    intro t i
    fin_cases i
    have hq := qlaw t
    have hr := rlaw t
    dsimp [difference,PhysHorizon.Frames.relativeDifference]
    linarith
  have lawZ : Hooke 1 (w^2) zero := harmonic_law _ _ _ _ _ (by ring)
  have hp : difference.position 0=zero.position 0 := by
    ext i
    simp [difference,zero,PhysHorizon.Frames.relativeDifference,position,harmonic]
  have hv : difference.velocity 0=zero.velocity 0 := by
    ext i
    simp [difference,zero,PhysHorizon.Frames.relativeDifference,velocity,harmonic]
  intro T t ht
  have h := harmonic_unique 1 (w^2) (by norm_num) (sq_pos_of_pos positive)
    difference zero lawD lawZ hp hv T t ht
  constructor <;> ext i
  · have hi := congrFun h.1 i
    exact sub_eq_zero.mp (by simpa [difference,zero,PhysHorizon.Frames.relativeDifference,harmonic] using hi)
  · have hi := congrFun h.2 i
    exact sub_eq_zero.mp (by simpa [difference,zero,PhysHorizon.Frames.relativeDifference,harmonic] using hi)

theorem resonant_nonzero : (secular 1 1).position (Real.pi/2) 0=Real.pi/2 := by
  simp [secular]

end
end PhysHorizon.Resonance
