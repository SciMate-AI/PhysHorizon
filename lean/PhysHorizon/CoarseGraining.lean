module

public import PhysHorizon.Bodies
public import PhysHorizon.Nonlinear
public import PhysHorizon.Probability
public import PhysHorizon.MechanicsInstances
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.CoarseGraining
noncomputable section
open PhysHorizon.Newton PhysHorizon.Bodies Matrix Finset

/-- A finite mass-weighted projection. It retains moments, not the microstate. -/
def average {k} (d : MassDistribution 1 k) (x : Fin k → ℝ) :=
  (∑ j, d.mass j*x j)/d.total

theorem average_constant {k} (d : MassDistribution 1 k) (c : ℝ) :
    average d (fun _ => c)=c := by
  simp only [average,← Finset.sum_mul,← d.total_eq]
  exact mul_div_cancel_left₀ _ d.total_positive.ne'

theorem average_add {k} (d : MassDistribution 1 k) (x y : Fin k → ℝ) :
    average d (fun j => x j+y j)=average d x+average d y := by
  simp [average,mul_add,Finset.sum_add_distrib,add_div]

theorem average_scale {k} (d : MassDistribution 1 k) (c : ℝ) (x : Fin k → ℝ) :
    average d (fun j => c*x j)=c*average d x := by
  simp only [average,← mul_assoc]
  simp_rw [mul_comm (d.mass _) c,mul_assoc]
  rw [← Finset.mul_sum]
  ring

def variance {k} (d : MassDistribution 1 k) (x : Fin k → ℝ) :=
  average d (fun j => (x j-average d x)^2)

theorem variance_nonnegative {k} (d : MassDistribution 1 k) (x : Fin k → ℝ) :
    0≤variance d x := by
  apply div_nonneg _ d.total_positive.le
  exact Finset.sum_nonneg (fun j _ => mul_nonneg (d.positive j).le (sq_nonneg _))

theorem variance_radius {k} (d : MassDistribution 1 k) (x : Fin k → ℝ) (R : ℝ)
    (radius : ∀ j, |x j-average d x|≤R) : variance d x≤R^2 := by
  have hh : ∑ j, d.mass j*(x j-average d x)^2≤∑ j, d.mass j*R^2 := by
    apply Finset.sum_le_sum
    intro j _
    apply mul_le_mul_of_nonneg_left _ (d.positive j).le
    have h := abs_le.mp (radius j)
    nlinarith [sq_abs (x j-average d x),abs_nonneg (x j-average d x)]
  apply (div_le_iff₀ d.total_positive).mpr
  change (∑ j, d.mass j*(x j-average d x)^2)≤R^2*d.total
  calc
    _ ≤ ∑ j, d.mass j*R^2 := hh
    _ = R^2*d.total := by rw [← Finset.sum_mul,← d.total_eq,mul_comm]

theorem variance_identity {k} (d : MassDistribution 1 k) (x : Fin k → ℝ) :
    variance d x=average d (fun j => (x j)^2)-(average d x)^2 := by
  have he : (fun j => (x j-average d x)^2)=
      (fun j => (x j)^2+(-2*average d x)*x j+(average d x)^2) := by funext j; ring
  rw [variance,he,average_add,average_add,average_scale,average_constant]
  ring

theorem affine_exact {k} (d : MassDistribution 1 k) (a b : ℝ) (x : Fin k → ℝ) :
    average d (fun j => a+b*x j)=a+b*average d x := by
  rw [average_add,average_constant,average_scale]

/-- The closure term is derived from the field, not supplied as a bound. -/
theorem quadratic_closure {k} (d : MassDistribution 1 k) (a b c : ℝ) (x : Fin k → ℝ) :
    average d (fun j => a+b*x j+c*(x j)^2)-
      (a+b*average d x+c*(average d x)^2)=c*variance d x := by
  rw [average_add,affine_exact,average_scale,variance_identity]
  ring

theorem closure_bound {k} (d : MassDistribution 1 k) (a b c budget : ℝ)
    (x : Fin k → ℝ) (bounded : variance d x≤budget) :
    |average d (fun j => a+b*x j+c*(x j)^2)-
      (a+b*average d x+c*(average d x)^2)| ≤ |c| * budget := by
  rw [quadratic_closure,abs_mul,abs_of_nonneg (variance_nonnegative d x)]
  exact mul_le_mul_of_nonneg_left bounded (abs_nonneg c)

theorem kinetic_decomposition {k} (d : MassDistribution 1 k) (v : Fin k → ℝ) :
    (∑ j, d.mass j*(v j)^2/2)=
      d.total*(average d v)^2/2+d.total*variance d v/2 := by
  calc
    _ = (∑ j, d.mass j*(v j)^2)/2 := (Finset.sum_div _ _ _).symm
    _ = d.total*average d (fun j => (v j)^2)/2 := by
      rw [average,mul_div_cancel₀ _ d.total_positive.ne']
    _ = _ := by rw [variance_identity]; ring

/-- Explicit microscopic dynamics imply the macroscopic residual for every
time. Antisymmetric internal forces cancel; no rigid-body hypothesis is used. -/
theorem center_dynamics {k} (d : MassDistribution 1 k) (q : Fin k → Motion 1)
    (internal : Fin k → Fin k → ℝ → Vec 1) (a b c : ℝ)
    (third : ∀ j l t i, internal j l t i= -internal l j t i)
    (law : ∀ j, SecondLaw (d.mass j) (q j) (fun t i =>
      d.mass j*(a+b*(q j).position t 0+c*((q j).position t 0)^2)+∑ l, internal j l t i)) :
    ∀ t, (d.motion q).acceleration t 0-
      (a+b*(d.motion q).position t 0+c*((d.motion q).position t 0)^2)=
      c*variance d (fun j => (q j).position t 0) := by
  intro t
  have hl := d.internal_cancel q
    (fun j t _ => d.mass j*(a+b*(q j).position t 0+c*((q j).position t 0)^2)) internal third law t 0
  have he : (d.motion q).acceleration t 0=
      average d (fun j => a+b*(q j).position t 0+c*((q j).position t 0)^2) := by
    apply (eq_div_iff d.total_positive.ne').mpr
    simpa only [mul_comm] using hl
  rw [he]
  exact quadratic_closure d a b c _

/-- The force closure error also controls actual trajectory error after
initial alignment and tube stability. Here x is the exact macroscopic model;
y is the actual projection of the microscopic solution. -/
theorem center_flow_bound {k} (d : MassDistribution 1 k) (q : Fin k → Motion 1)
    (internal : Fin k → Fin k → ℝ → Vec 1) (a b c : ℝ)
    (third : ∀ j l t i, internal j l t i= -internal l j t i)
    (law : ∀ j, SecondLaw (d.mass j) (q j) (fun t i =>
      d.mass j*(a+b*(q j).position t 0+c*((q j).position t 0)^2)+∑ l, internal j l t i))
    (x : Motion 1) (S : Set (ℝ × ℝ)) (t0 t1 delta K budget : ℝ)
    (macroLaw : SecondLaw 1 x (fun t _ => a+b*x.position t 0+c*(x.position t 0)^2))
    (tube : ∀ t ∈ Set.Icc t0 t1,
      (x.position t 0,x.velocity t 0)∈S ∧
        ((d.motion q).position t 0,(d.motion q).velocity t 0)∈S)
    (lip : ∀ u ∈ S, ∀ v ∈ S,
      ‖(u.2,a+b*u.1+c*u.1^2)-(v.2,a+b*v.1+c*v.1^2)‖≤K*‖u-v‖)
    (variance_bound : ∀ t ∈ Set.Icc t0 t1, variance d (fun j => (q j).position t 0)≤budget)
    (initial : ‖(x.position t0 0,x.velocity t0 0)-
      ((d.motion q).position t0 0,(d.motion q).velocity t0 0)‖≤delta) :
    ∀ t ∈ Set.Icc t0 t1,
      ‖(x.position t 0,x.velocity t 0)-
        ((d.motion q).position t 0,(d.motion q).velocity t 0)‖≤
          gronwallBound delta K (|c| * budget) (t-t0) := by
  apply PhysHorizon.Nonlinear.residual_flow_bound
    (fun (_ : ℝ) (z : ℝ × ℝ) => (z.2,a+b*z.1+c*z.1^2))
    (fun t => (x.position t 0,x.velocity t 0))
    (fun t => ((d.motion q).position t 0,(d.motion q).velocity t 0))
    (fun t => (x.velocity t 0,x.acceleration t 0))
    (fun t => ((d.motion q).velocity t 0,(d.motion q).acceleration t 0)) S t0 t1 delta K (|c| * budget)
    (fun t => (x.position_derivative t 0).prodMk (x.velocity_derivative t 0))
    (fun t => ((d.motion q).position_derivative t 0).prodMk ((d.motion q).velocity_derivative t 0))
    tube (fun _ _ => lip) _ _ initial
  · intro t ht
    apply Prod.ext
    · rfl
    · simpa using macroLaw t 0
  · intro t ht
    have h := center_dynamics d q internal a b c third law t
    simp only [Prod.mk_sub_mk,sub_self,Prod.norm_def,Real.norm_eq_abs,abs_zero]
    rw [h,abs_mul,abs_of_nonneg (variance_nonnegative d _)]
    rw [max_eq_right (mul_nonneg (abs_nonneg c) (variance_nonnegative d _))]
    exact mul_le_mul_of_nonneg_left (variance_bound t ht) (abs_nonneg c)

/-- An exact many-to-one horizon link for every solution of the coupled
two-particle spring equations. Coupling cancels in the center equation. -/
def equalPair (m : ℝ) (positive : 0<m) : MassDistribution 1 2 where
  mass := ![m,m]
  positive j := by fin_cases j <;> exact positive
  total := 2*m
  total_eq := by simp [Fin.sum_univ_succ]; ring
  total_positive := by positivity

def coordinateParticle (q : Motion 2) (j : Fin 2) : Motion 1 where
  position t _ := q.position t j
  velocity t _ := q.velocity t j
  acceleration t _ := q.acceleration t j
  position_derivative t _ := q.position_derivative t j
  velocity_derivative t _ := q.velocity_derivative t j

theorem coupled_center_exact (m k coupling : ℝ) (positive : 0<m) (q : Motion 2)
    (law : PhysHorizon.Oscillations.Law
      (PhysHorizon.MechanicsInstances.massPair m m)
      (PhysHorizon.MechanicsInstances.stiffnessPair k coupling) q) :
    SecondLaw (2*m) ((equalPair m positive).motion (coordinateParticle q))
      (fun t _ => -2*k*((equalPair m positive).motion (coordinateParticle q)).position t 0) := by
  intro t i
  have h0 := congrFun (law t) 0
  have h1 := congrFun (law t) 1
  simp [PhysHorizon.MechanicsInstances.massPair,PhysHorizon.MechanicsInstances.stiffnessPair,
    Matrix.mulVec,dotProduct,Fin.sum_univ_succ] at h0 h1
  simp [MassDistribution.motion,MassDistribution.center,equalPair,coordinateParticle,
    Fin.sum_univ_succ]
  field_simp [positive.ne']
  linear_combination h0+h1

/-- Same retained center and velocity, different spread and acceleration.
Thus the nonlinear external field does not define an exact closed quotient
on center position and velocity alone. -/
theorem nonlinear_closure_not_identifiable :
    let d := equalPair 1 (by norm_num)
    average d (![-1,1]:Fin 2 → ℝ)=average d (0:Fin 2 → ℝ) ∧
    average d (fun j => (( ![-1,1]:Fin 2 → ℝ) j)^2)≠
      average d (fun j => ((0:Fin 2 → ℝ) j)^2) := by
  norm_num [average,equalPair,Fin.sum_univ_succ]

/-- A real all-time microscopic solution witnesses the closure failure:
two stationary particles at x=+-1 in acceleration field x^2-1. Their center
stays at zero, although the uncorrected point model predicts acceleration -1. -/
def equilibriumCloud (j : Fin 2) : Motion 1 :=
  constantForce 1 (![(![-1,1]:Fin 2 → ℝ) j]) 0 0

theorem equilibrium_cloud_laws :
    (∀ j, SecondLaw 1 (equilibriumCloud j)
      (fun t _ => ((equilibriumCloud j).position t 0)^2-1)) ∧
    ¬SecondLaw 2 ((equalPair 1 (by norm_num)).motion equilibriumCloud)
      (fun t _ => 2*((((equalPair 1 (by norm_num)).motion equilibriumCloud).position t 0)^2-1)) := by
  constructor
  · intro j t i
    fin_cases j <;> simp [equilibriumCloud,constantForce]
  · intro law
    have he := law 0 0
    norm_num [MassDistribution.motion,MassDistribution.center,equalPair,equilibriumCloud,
      constantForce,Fin.sum_univ_succ] at he

/-- Same experiment and observable: separated prediction/error sets cannot
both contain a single outcome. This is a conditional incompatibility theorem. -/
theorem incompatible_predictions (p q ep eq : ℝ) (separated : ep+eq < |p-q|) :
    ¬∃ observed : ℝ, |p-observed|≤ep ∧ |q-observed|≤eq := by
  rintro ⟨observed,hp,hq⟩
  have ht := PhysHorizon.Composition.scalar_triangle p observed q ep eq hp
    (by simpa only [abs_sub_comm] using hq)
  linarith

/-- On a shared probability space, incompatible prediction bands force the
sum of the two failure probabilities to be at least one. No independence. -/
theorem incompatible_coverage {Ω : Type*} [MeasurableSpace Ω]
    (μ : MeasureTheory.Measure Ω) [MeasureTheory.IsProbabilityMeasure μ]
    (observed : Ω → ℝ) (p q ep eq dp dq : ℝ)
    (A B : Set Ω) (hA : MeasurableSet A) (hB : MeasurableSet B)
    (hp : ∀ w, w∉A → |p-observed w|≤ep)
    (hq : ∀ w, w∉B → |q-observed w|≤eq)
    (pa : μ.real A≤dp) (pb : μ.real B≤dq)
    (separated : ep+eq < |p-q|) : 1≤dp+dq := by
  have he : A∪B=Set.univ := by
    apply Set.eq_univ_of_forall
    intro w
    by_contra hn
    exact incompatible_predictions p q ep eq separated
      ⟨observed w,hp w (fun ha => hn (Or.inl ha)),hq w (fun hb => hn (Or.inr hb))⟩
  have hu := PhysHorizon.Probability.union_failure μ A B dp dq pa pb
  simpa only [he,MeasureTheory.probReal_univ] using hu

end
end PhysHorizon.CoarseGraining
