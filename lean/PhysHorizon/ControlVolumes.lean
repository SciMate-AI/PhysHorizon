module

public import PhysHorizon.ContinuumIntegral
public import Mathlib.MeasureTheory.Integral.DivergenceTheorem

/-! Local field semantics connected to actual box-boundary flux integrals.
Moving endpoints are material paths, with real chain rules and a checked
spatial primitive. Merely declaring a mesh/control-volume capability is not
a conservation proof. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.ControlVolumes
noncomputable section
open PhysHorizon.Newton PhysHorizon.Continuum PhysHorizon.ContinuumIntegral
open PhysHorizon.Analytical MeasureTheory Matrix Finset

def outwardFlux {n : ℕ} (j : VectorField (n+1)) (a b : Vec (n+1)) (t : ℝ) :=
  ∑ i : Fin (n+1),
    ((∫ x in Set.Icc (a ∘ Fin.succAbove i) (b ∘ Fin.succAbove i),
      (j i).value (t,Fin.insertNth i (b i) x))-
     (∫ x in Set.Icc (a ∘ Fin.succAbove i) (b ∘ Fin.succAbove i),
      (j i).value (t,Fin.insertNth i (a i) x)))

theorem spatial_differential {n : ℕ} (f : ScalarField n) (t : ℝ) (x : Vec n) :
    HasFDerivAt (fun y => f.value (t,y)) (potentialDifferential (f.grad (t,x))) x := by
  convert (f.derivative (t,x)).comp x ((hasFDerivAt_const t x).prodMk (hasFDerivAt_id x)) using 1
  · rfl
  · apply ContinuousLinearMap.ext
    intro u
    simp [differential]

theorem box_divergence {n : ℕ} (j : VectorField (n+1)) (a b : Vec (n+1))
    (ordered : a≤b) (t : ℝ)
    (integrable : IntegrableOn (fun x => divergence j (t,x)) (Set.Icc a b)) :
    (∫ x in Set.Icc a b, divergence j (t,x))=outwardFlux j a b t := by
  have he := integral_divergence_of_hasFDerivAt_off_countable' a b ordered
    (fun i x => (j i).value (t,x))
    (fun i x => potentialDifferential ((j i).grad (t,x))) ∅ Set.countable_empty
    (fun i => (continuous_iff_continuousAt.mpr (fun x =>
      (spatial_differential (j i) t x).continuousAt)).continuousOn)
    (fun x _ i => spatial_differential (j i) t x)
  have hp (x : Vec (n+1)) :
      (∑ i, potentialDifferential ((j i).grad (t,x)) (Pi.single i 1))=
        divergence j (t,x) := by
    simp [potentialDifferential,dotProductBilin,dotProduct,divergence,Pi.single_apply,
      Finset.sum_ite_eq']
  simpa only [hp,outwardFlux] using he (by simpa only [hp] using integrable)

theorem local_to_box_balance {n : ℕ} (rho : ScalarField (n+1))
    (j : VectorField (n+1)) (a b : Vec (n+1)) (ordered : a≤b) (t : ℝ)
    (integrable : IntegrableOn (fun x => divergence j (t,x)) (Set.Icc a b))
    (law : ∀ x∈Set.Icc a b, rho.dt (t,x)+divergence j (t,x)=0) :
    (∫ x in Set.Icc a b, rho.dt (t,x))= -outwardFlux j a b t := by
  calc
    _=(∫ x in Set.Icc a b, -divergence j (t,x)) := by
      apply setIntegral_congr_fun measurableSet_Icc
      intro x hx
      linarith [law x hx]
    _= _ := by rw [integral_neg,box_divergence j a b ordered t integrable]

/-- An antiderivative with its actual space-time differential. This is an
analytic witness, not a mass-conservation assumption. -/
structure Primitive (rho : ScalarField 1) where
  field : ScalarField 1
  spatial : ∀ t x, field.grad (t,![x]) 0=rho.value (t,![x])
  mixed : ∀ t x, HasDerivAt (fun y => field.dt (t,![y])) (rho.dt (t,![x])) x

theorem moving_mass (rho : ScalarField 1) (P : Primitive rho)
    (rho_continuous : ∀ t, Continuous (fun x => rho.value (t,![x])))
    (left right : Motion 1) (t : ℝ) :
    HasDerivAt (fun s => mass rho (left.position s 0) (right.position s 0) s)
      (P.field.dt (t,![right.position t 0])-P.field.dt (t,![left.position t 0])+
        rho.value (t,![right.position t 0])*right.velocity t 0-
        rho.value (t,![left.position t 0])*left.velocity t 0) t := by
  have he (s : ℝ) : mass rho (left.position s 0) (right.position s 0) s=
      P.field.value (s,right.position s)-P.field.value (s,left.position s) := by
    have hh := intervalIntegral.integral_eq_sub_of_hasDerivAt
      (fun x _ => by simpa only [P.spatial] using spatial_derivative P.field s x)
      ((rho_continuous s).intervalIntegrable (left.position s 0) (right.position s 0))
    have hx (q : Motion 1) : (![q.position s 0]:Vec 1)=q.position s := by ext i; fin_cases i; rfl
    simpa only [mass,hx] using hh
  simp_rw [he]
  have hd (q : Motion 1) : HasDerivAt (fun s => P.field.value (s,q.position s))
      (P.field.dt (t,q.position t)+P.field.grad (t,q.position t) 0*q.velocity t 0) t := by
    convert (P.field.derivative (t,q.position t)).comp_hasDerivAt t
      ((hasDerivAt_id t).prodMk (hasDerivAt_pi.mpr (q.position_derivative t))) using 1
    · rfl
    · simp [Continuum.differential,potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
  convert (hd right).sub (hd left) using 1
  have hx (q : Motion 1) : q.position t=(![q.position t 0]:Vec 1) := by ext i; fin_cases i; rfl
  have hg (q : Motion 1) : P.field.grad (t,q.position t) 0=rho.value (t,![q.position t 0]) := by
    convert P.spatial t (q.position t 0) using 1 <;> rw [← hx q]
  have ht (q : Motion 1) : P.field.dt (t,q.position t)=P.field.dt (t,![q.position t 0]) :=
    congrArg (fun x => P.field.dt (t,x)) (hx q)
  rw [hg right,hg left,ht right,ht left]
  ring

theorem reynolds_balance (rho : ScalarField 1) (P : Primitive rho)
    (rho_continuous : ∀ t, Continuous (fun x => rho.value (t,![x])))
    (j : ScalarField 1) (left right : Motion 1) (t : ℝ)
    (continuity : ∀ x, rho.dt (t,![x])+j.grad (t,![x]) 0=0) :
    HasDerivAt (fun s => mass rho (left.position s 0) (right.position s 0) s)
      ((j.value (t,![left.position t 0])-rho.value (t,![left.position t 0])*left.velocity t 0)-
        (j.value (t,![right.position t 0])-rho.value (t,![right.position t 0])*right.velocity t 0)) t := by
  convert moving_mass rho P rho_continuous left right t using 1
  have hd (x : ℝ) : HasDerivAt (fun y => P.field.dt (t,![y])+j.value (t,![y])) 0 x := by
    convert (P.mixed t x).add (spatial_derivative j t x) using 1
    exact (continuity x).symm
  have he := is_const_of_deriv_eq_zero (fun x => (hd x).differentiableAt)
    (fun x => (hd x).deriv) (left.position t 0) (right.position t 0)
  linarith

end
end PhysHorizon.ControlVolumes
