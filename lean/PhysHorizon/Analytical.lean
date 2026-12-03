module

public import PhysHorizon.Bodies
public import Mathlib.MeasureTheory.Integral.IntervalIntegral.IntegrationByParts
public import Mathlib.Analysis.Calculus.Deriv.Prod
public import Mathlib.Analysis.Calculus.FDeriv.Pi

/-! Natural mechanics in any finite Cartesian dimension, actual partial
derivatives and exact coordinate constraints. The variational package below
uses an actual action integral for a quadratic natural Lagrangian. -/

@[expose] public section
namespace PhysHorizon.Analytical
noncomputable section
open PhysHorizon.Newton PhysHorizon.Mechanics Matrix Finset

def potentialDifferential {n} (g : Vec n) : Vec n →L[ℝ] ℝ :=
  ((dotProductBilin ℝ ℝ) g).toContinuousLinearMap

def PotentialGradient {n} (U : Vec n → ℝ) (g : Vec n → Vec n) : Prop :=
  ∀ x, HasFDerivAt U (potentialDifferential (g x)) x

def naturalL {n} (m : ℝ) (U : Vec n → ℝ) (x v : Vec n) :=
  (m/2)*∑ i, (v i)^2-U x
def naturalH {n} (m : ℝ) (U : Vec n → ℝ) (x p : Vec n) :=
  (1/(2*m))*∑ i, (p i)^2+U x

theorem lagrangian_velocity_partial {n} (m : ℝ) (U : Vec n → ℝ) (x v : Vec n) (i : Fin n) :
    HasDerivAt (fun z => naturalL m U x (Function.update v i z)) (m*v i) (v i) := by
  classical
  have hf : (fun z => naturalL m U x (Function.update v i z))=
      (fun z => (m/2)*(z^2+∑ j ∈ Finset.univ.erase i, (v j)^2)-U x) := by
    funext z
    unfold naturalL
    congr 2
    rw [← Finset.add_sum_erase _ _ (Finset.mem_univ i)]
    simp only [Function.update_self]
    congr 1
    apply Finset.sum_congr rfl
    intro j hj
    rw [Function.update_of_ne (Finset.ne_of_mem_erase hj)]
  rw [hf]
  convert ((((hasDerivAt_id (v i)).pow 2).add_const (∑ j ∈ Finset.univ.erase i, (v j)^2)).const_mul (m/2)).sub_const (U x) using 1
  · rfl
  · simp; ring

theorem lagrangian_position_partial {n} (m : ℝ) (U : Vec n → ℝ) (g : Vec n → Vec n)
    (h : PotentialGradient U g) (x v : Vec n) (i : Fin n) :
    HasDerivAt (fun z => naturalL m U (Function.update x i z) v) (-g x i) (x i) := by
  have hpath := hasFDerivAt_update (𝕜 := ℝ) (E := fun _ : Fin n => ℝ) x (i := i) (x i)
  have houter : HasFDerivAt U (potentialDifferential (g x)) (Function.update x i (x i)) := by
    simpa using h x
  have hh := houter.comp (x i) hpath
  have hd : HasDerivAt (fun z => U (Function.update x i z)) (g x i) (x i) := by
    convert hh.hasDerivAt using 1
    · rfl
    · simp [potentialDifferential,ContinuousLinearMap.comp_apply,Pi.single_apply,
        dotProductBilin,dotProduct,ite_apply,mul_ite]
      have hp (j : Fin n) : (if j=i then ContinuousLinearMap.id ℝ ℝ else 0) (1:ℝ)=
          if j=i then 1 else 0 := by split_ifs <;> simp
      simp_rw [hp]
      simp
  convert hd.const_sub ((m/2)*∑ j, (v j)^2) using 1
  rfl

def EulerLagrange {n} (m : ℝ) (g : Vec n → Vec n) (q : Motion n) : Prop :=
  ∀ t i, HasDerivAt (fun s => m*q.velocity s i) (-g (q.position t) i) t

def Hamilton {n} (m : ℝ) (g : Vec n → Vec n) (q : Motion n) : Prop :=
  (∀ t i, q.velocity t i=momentum m q t i/m) ∧
  ∀ t i, HasDerivAt (fun s => momentum m q s i) (-g (q.position t) i) t

theorem newton_euler_lagrange {n} (m : ℝ) (g : Vec n → Vec n) (q : Motion n) :
    SecondLaw m q (fun t => -g (q.position t)) ↔ EulerLagrange m g q := by
  constructor
  · intro law t i
    exact momentum_derivative m q _ law t i
  · intro h t i
    exact ((q.velocity_derivative t i).const_mul m).unique (h t i)

theorem newton_hamilton {n} (m : ℝ) (hm : m ≠ 0) (g : Vec n → Vec n) (q : Motion n) :
    SecondLaw m q (fun t => -g (q.position t)) ↔ Hamilton m g q := by
  constructor
  · intro h
    refine ⟨?_,(newton_euler_lagrange m g q).mp h⟩
    intro t i
    simp [momentum,hm]
  · intro h
    exact (newton_euler_lagrange m g q).mpr h.2

theorem legendre_energy {n} (m : ℝ) (hm : m ≠ 0) (U : Vec n → ℝ) (x v : Vec n) :
    (∑ i, (m*v i)*v i)-naturalL m U x v=naturalH m U x (fun i => m*v i) := by
  simp only [naturalL,naturalH]
  simp_rw [mul_pow]
  rw [← Finset.mul_sum]
  have hs : (∑ i, m*v i*v i)=m*∑ i, (v i)^2 := by
    rw [Finset.mul_sum]
    exact Finset.sum_congr rfl (fun i _ => by ring)
  rw [hs]
  field_simp
  ring

theorem hamiltonian_position_partial {n} (m : ℝ) (U : Vec n → ℝ) (g : Vec n → Vec n)
    (h : PotentialGradient U g) (x p : Vec n) (i : Fin n) :
    HasDerivAt (fun z => naturalH m U (Function.update x i z) p) (g x i) (x i) := by
  have hd := (lagrangian_position_partial 0 U g h x p i).neg
  have he : (fun z => naturalH m U (Function.update x i z) p)=
      (fun z => -naturalL 0 U (Function.update x i z) p+(1/(2*m))*∑ j, (p j)^2) := by
    funext z
    simp [naturalH,naturalL]
    ring
  rw [he]
  simpa using hd.add_const ((1/(2*m))*∑ j, (p j)^2)

theorem hamiltonian_momentum_partial {n} (m : ℝ) (U : Vec n → ℝ) (x p : Vec n) (i : Fin n) :
    HasDerivAt (fun z => naturalH m U x (Function.update p i z)) (p i/m) (p i) := by
  have hd := lagrangian_velocity_partial (1/m) (fun _ => (0:ℝ)) x p i
  have he : (fun z => naturalH m U x (Function.update p i z))=
      (fun z => naturalL (1/m) (fun _ => (0:ℝ)) x (Function.update p i z)+U x) := by
    funext z
    simp only [naturalH,naturalL,sub_zero]
    ring
  rw [he]
  simpa [div_eq_mul_inv,mul_comm] using hd.add_const (U x)

theorem potential_chain {n} (U : Vec n → ℝ) (g : Vec n → Vec n)
    (h : PotentialGradient U g) (q : Motion n) (t : ℝ) :
    HasDerivAt (fun s => U (q.position s)) (∑ i, g (q.position t) i*q.velocity t i) t := by
  convert (h (q.position t)).comp_hasDerivAt t (hasDerivAt_pi.mpr (q.position_derivative t)) using 1
  · rfl
  · rfl

theorem conservative_energy {n} (m : ℝ) (U : Vec n → ℝ) (g : Vec n → Vec n)
    (hU : PotentialGradient U g) (q : Motion n)
    (h : SecondLaw m q (fun t => -g (q.position t))) (T : ℝ) :
    ∀ t ∈ Set.Icc (0 : ℝ) T, kinetic m q t+U (q.position t)=kinetic m q 0+U (q.position 0) := by
  apply energy_conservation m q _ h
  intro t _
  simpa [power,Finset.sum_neg_distrib] using potential_chain U g hU q t

/-- Linear holonomic constraints and their tangent virtual displacements.
Multiplier reaction annihilates every admissible displacement by theorem. -/
def Constraint {n r} (A : Matrix (Fin r) (Fin n) ℝ) (b : Vec r) (x : Vec n) : Prop := A*ᵥx=b
def Tangent {n r} (A : Matrix (Fin r) (Fin n) ℝ) (δ : Vec n) : Prop := A*ᵥδ=0
def Reaction {n r} (A : Matrix (Fin r) (Fin n) ℝ) (multipliers : Vec r) : Vec n := A.transpose*ᵥmultipliers

theorem ideal_reaction {n r} (A : Matrix (Fin r) (Fin n) ℝ) (multipliers : Vec r) (δ : Vec n)
    (h : Tangent A δ) : Reaction A multipliers ⬝ᵥ δ=0 := by
  rw [Reaction,mulVec_transpose,← dotProduct_mulVec]
  simp [show A*ᵥδ=0 from h]

theorem dalembert {n r} (m : ℝ) (a F : Vec n) (A : Matrix (Fin r) (Fin n) ℝ) (multipliers : Vec r)
    (h : ∀ i, m*a i=F i+Reaction A multipliers i) (δ : Vec n) (hd : Tangent A δ) :
    (fun i => F i-m*a i) ⬝ᵥ δ=0 := by
  have he : (fun i => F i-m*a i) = -Reaction A multipliers := by
    funext i
    have hi := h i
    dsimp
    linarith
  rw [he,neg_dotProduct,ideal_reaction A multipliers δ hd,neg_zero]

theorem cyclic_momentum {n} (m : ℝ) (g : Vec n → Vec n) (q : Motion n)
    (h : EulerLagrange m g q) (i : Fin n) (a b : ℝ)
    (cyclic : ∀ t ∈ Set.Icc a b, g (q.position t) i=0) :
    ∀ t ∈ Set.Icc a b, momentum m q t i=momentum m q a i := by
  apply constant_of_has_deriv_right_zero
  · intro t _
    exact (h t i).continuousAt.continuousWithinAt
  · intro t ht
    simpa [momentum,cyclic t ⟨ht.1,ht.2.le⟩] using (h t i).hasDerivWithinAt (s := Set.Ici t)

open MeasureTheory intervalIntegral

def quadraticAction (m k : ℝ) (x v : ℝ → ℝ) (a b : ℝ) :=
  ∫ t in a..b, m/2*(v t)^2-k/2*(x t)^2

def firstVariation (m k : ℝ) (x v η dη : ℝ → ℝ) (a b : ℝ) :=
  ∫ t in a..b, m*v t*dη t-k*x t*η t

theorem action_expansion (m k : ℝ) (x v η dη : ℝ → ℝ) (a b ε : ℝ)
    (hx : Continuous x) (hv : Continuous v) (hη : Continuous η) (hdη : Continuous dη) :
    quadraticAction m k (fun t => x t+ε*η t) (fun t => v t+ε*dη t) a b=
      quadraticAction m k x v a b+ε*firstVariation m k x v η dη a b+
      ε^2*quadraticAction m k η dη a b := by
  have h0 : IntervalIntegrable (fun t => m/2*(v t)^2-k/2*(x t)^2) volume a b :=
    ((continuous_const.mul (hv.pow 2)).sub (continuous_const.mul (hx.pow 2))).intervalIntegrable a b
  have h1 : IntervalIntegrable (fun t => ε*(m*v t*dη t-k*x t*η t)) volume a b :=
    (continuous_const.mul (((continuous_const.mul hv).mul hdη).sub ((continuous_const.mul hx).mul hη))).intervalIntegrable a b
  have h2 : IntervalIntegrable (fun t => ε^2*(m/2*(dη t)^2-k/2*(η t)^2)) volume a b :=
    (continuous_const.mul ((continuous_const.mul (hdη.pow 2)).sub (continuous_const.mul (hη.pow 2)))).intervalIntegrable a b
  unfold quadraticAction firstVariation
  have he : (fun t => m/2*(v t+ε*dη t)^2-k/2*(x t+ε*η t)^2)=
      (fun t => (m/2*(v t)^2-k/2*(x t)^2)+ε*(m*v t*dη t-k*x t*η t)+
        ε^2*(m/2*(dη t)^2-k/2*(η t)^2)) := by funext t; ring
  rw [he,integral_add (h0.add h1) h2,integral_add h0 h1,intervalIntegral.integral_const_mul,intervalIntegral.integral_const_mul]

theorem action_derivative (m k : ℝ) (x v η dη : ℝ → ℝ) (a b : ℝ)
    (hx : Continuous x) (hv : Continuous v) (hη : Continuous η) (hdη : Continuous dη) :
    HasDerivAt (fun ε => quadraticAction m k (fun t => x t+ε*η t)
      (fun t => v t+ε*dη t) a b) (firstVariation m k x v η dη a b) 0 := by
  have he : (fun ε => quadraticAction m k (fun t => x t+ε*η t) (fun t => v t+ε*dη t) a b)=
      (fun ε => quadraticAction m k x v a b+ε*firstVariation m k x v η dη a b+
        ε^2*quadraticAction m k η dη a b) := funext (fun ε => action_expansion m k x v η dη a b ε hx hv hη hdη)
  rw [he]
  convert (((hasDerivAt_id (0:ℝ)).mul_const (firstVariation m k x v η dη a b)).const_add (quadraticAction m k x v a b)).add
    (((hasDerivAt_id (0:ℝ)).pow 2).mul_const (quadraticAction m k η dη a b)) using 1
  · rfl
  · norm_num

theorem hamilton_stationary (m k : ℝ) (q : Motion 1) (η dη : ℝ → ℝ) (a b : ℝ)
    (hη : ∀ t, HasDerivAt η (dη t) t) (hdη : Continuous dη)
    (ha : Continuous (fun t => q.acceleration t 0))
    (law : ∀ t, m*q.acceleration t 0= -k*q.position t 0)
    (endpoints : η a=0 ∧ η b=0) :
    HasDerivAt (fun ε => quadraticAction m k (fun t => q.position t 0+ε*η t)
      (fun t => q.velocity t 0+ε*dη t) a b) 0 0 := by
  have hx : Continuous (fun t => q.position t 0) := continuous_iff_continuousAt.mpr (fun t => (q.position_derivative t 0).continuousAt)
  have hv : Continuous (fun t => q.velocity t 0) := continuous_iff_continuousAt.mpr (fun t => (q.velocity_derivative t 0).continuousAt)
  have he : Continuous η := continuous_iff_continuousAt.mpr (fun t => (hη t).continuousAt)
  have hib := integral_deriv_mul_eq_sub_of_hasDerivAt
    ((continuous_const.mul hv).continuousOn) he.continuousOn
    (fun t _ => (q.velocity_derivative t 0).const_mul m) (fun t _ => hη t)
    ((continuous_const.mul ha).intervalIntegrable a b) (hdη.intervalIntegrable a b)
  simp only [Pi.mul_apply] at hib
  have hz : firstVariation m k (fun t => q.position t 0) (fun t => q.velocity t 0) η dη a b=0 := by
    unfold firstVariation
    have hh : (fun t => m*q.acceleration t 0*η t+(m*q.velocity t 0)*dη t)=
        (fun t => m*q.velocity t 0*dη t-k*q.position t 0*η t) := by
      funext t
      rw [law t]
      ring
    rw [hh,endpoints.1,endpoints.2] at hib
    simpa using hib
  simpa [hz] using action_derivative m k (fun t => q.position t 0) (fun t => q.velocity t 0) η dη a b hx hv he hdη

end
end PhysHorizon.Analytical
