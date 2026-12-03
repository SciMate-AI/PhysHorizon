module

public import PhysHorizon.Analytical
public import PhysHorizon.Lagrangian
public import Mathlib.Analysis.Matrix.PosDef
public import Mathlib.Analysis.SpecialFunctions.Complex.Arg
public import Mathlib.Algebra.Order.Star.Real
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.DerivHyp
public import Mathlib.Analysis.ODE.ExistUnique

/-! Coupled linear motion. Mass and stiffness act on the actual derivatives
of Motion. Spectral bases and both inverse coordinate maps are constructed;
existence, uniqueness and complete solution forms are proved separately from
individual mode calculations, for arbitrary real symmetric stiffness. -/

@[expose] public section
namespace PhysHorizon.Oscillations
noncomputable section
open PhysHorizon.Newton PhysHorizon.Mechanics PhysHorizon.Frames Matrix Finset

def quadratic {n} (A : Mat n) (x : Vec n) := (x ⬝ᵥ (A*ᵥx))/2

/-- The quadratic form has its actual joint differential. Symmetry is needed
to identify the gradient with A x, rather than (A+Aᵀ)x/2. -/
theorem quadratic_fderivative {n} (A : Mat n) (hA : A.transpose=A) (x : Vec n) :
    HasFDerivAt (quadratic A) (PhysHorizon.Analytical.potentialDifferential (A*ᵥx)) x := by
  let coord (i : Fin n) : Vec n →L[ℝ] ℝ := ContinuousLinearMap.proj i
  let row (i : Fin n) : Vec n →L[ℝ] ℝ := PhysHorizon.Analytical.potentialDifferential (A i)
  have hh := (HasFDerivAt.sum (u := Finset.univ) (fun i _ =>
    (coord i |>.hasFDerivAt (x := x)).mul (row i |>.hasFDerivAt (x := x)))).const_mul (1/2 : ℝ)
  convert hh using 1
  · funext v
    simp [quadratic,mulVec,dotProduct,coord,row,PhysHorizon.Analytical.potentialDifferential,dotProductBilin]
    ring
  · apply ContinuousLinearMap.ext
    intro v
    simp only [smul_apply,sum_apply,add_apply,smul_eq_mul]
    change (A*ᵥx) ⬝ᵥ v=(1/2 : ℝ)*(∑ i, (x i*(A*ᵥv) i+(A*ᵥx) i*v i))
    rw [Finset.sum_add_distrib]
    change (A*ᵥx) ⬝ᵥ v=(1/2 : ℝ)*(x ⬝ᵥ (A*ᵥv)+(A*ᵥx) ⬝ᵥ v)
    rw [dotProduct_mulVec,← mulVec_transpose,hA,dotProduct_comm]
    ring

/-- A genuine L(t,q,v)=vᵀMv/2-qᵀKq/2, including all partials and their
joint Fréchet derivative, for arbitrary symmetric mass and stiffness. -/
def quadraticJet {n} (M K : Mat n) (hM : M.transpose=M) (hK : K.transpose=K) :
    PhysHorizon.Lagrangian.Jet n where
  value z := quadratic M z.2.2-quadratic K z.2.1
  dt _ := 0
  dq z := -(K*ᵥz.2.1)
  dv z := M*ᵥz.2.2
  derivative z := by
    let qmap : PhysHorizon.Lagrangian.State n →L[ℝ] Vec n :=
      (ContinuousLinearMap.fst ℝ (Vec n) (Vec n)).comp
        (ContinuousLinearMap.snd ℝ ℝ (Vec n × Vec n))
    let vmap : PhysHorizon.Lagrangian.State n →L[ℝ] Vec n :=
      (ContinuousLinearMap.snd ℝ (Vec n) (Vec n)).comp
        (ContinuousLinearMap.snd ℝ ℝ (Vec n × Vec n))
    have hh := ((quadratic_fderivative M hM z.2.2).comp z vmap.hasFDerivAt).sub
      ((quadratic_fderivative K hK z.2.1).comp z qmap.hasFDerivAt)
    convert hh using 1
    · rfl
    · apply ContinuousLinearMap.ext
      intro v
      rcases v with ⟨dt,dq,dv⟩
      simp [PhysHorizon.Lagrangian.differential_apply,qmap,vmap,
        PhysHorizon.Analytical.potentialDifferential,dotProductBilin,dotProduct,
        ContinuousLinearMap.comp_apply,Finset.sum_neg_distrib]
      ring

theorem symmetric_pairing {n} (A : Mat n) (hA : A.transpose=A) (x y : Vec n) :
    x ⬝ᵥ (A*ᵥy)=y ⬝ᵥ (A*ᵥx) := by
  rw [dotProduct_mulVec,← mulVec_transpose,hA,dotProduct_comm]

theorem quadratic_derivative {n} (A : Mat n) (hA : A.transpose=A)
    (x dx : ℝ → Vec n) (h : ∀ t i, HasDerivAt (fun s => x s i) (dx t i) t) (t : ℝ) :
    HasDerivAt (fun s => quadratic A (x s)) (dx t ⬝ᵥ (A*ᵥx t)) t := by
  have hm (i : Fin n) : HasDerivAt (fun s => (A*ᵥx s) i) ((A*ᵥdx t) i) t := by
    convert HasDerivAt.sum (u := Finset.univ)
      (fun j _ => (h t j).const_mul (A i j)) using 1
    · funext s
      simp [mulVec,dotProduct,Finset.sum_apply]
    · rfl
  have hh := (HasDerivAt.sum (u := Finset.univ) (fun i _ => (h t i).mul (hm i))).div_const 2
  convert hh using 1
  · funext s
    simp [quadratic,dotProduct,Finset.sum_apply]
  · simp only [Finset.sum_add_distrib]
    change dx t ⬝ᵥ (A*ᵥx t)=(dx t ⬝ᵥ (A*ᵥx t)+x t ⬝ᵥ (A*ᵥdx t))/2
    rw [symmetric_pairing A hA (x t) (dx t)]
    ring

def Law {n} (M K : Mat n) (q : Motion n) : Prop :=
  ∀ t, M*ᵥq.acceleration t+K*ᵥq.position t=0

/-- The matrix equation is derived from the partials of the actual
quadratic Lagrangian in both directions. -/
theorem quadratic_euler_lagrange {n} (M K : Mat n)
    (hM : M.transpose=M) (hK : K.transpose=K) (q : Motion n) (D : Set ℝ) :
    PhysHorizon.Lagrangian.EulerLagrangeOn (quadraticJet M K hM hK) q D ↔
      ∀ t ∈ D, M*ᵥq.acceleration t+K*ᵥq.position t=0 := by
  have hd (t : ℝ) (i : Fin n) : HasDerivAt (fun s => (M*ᵥq.velocity s) i)
      ((M*ᵥq.acceleration t) i) t := by
    convert HasDerivAt.sum (u := Finset.univ)
      (fun j _ => (q.velocity_derivative t j).const_mul (M i j)) using 1
    · funext s; simp [mulVec,dotProduct,Finset.sum_apply]
    · rfl
  constructor
  · intro h t ht
    ext i
    have he := (hd t i).unique (h t ht i)
    change (M*ᵥq.acceleration t) i+(K*ᵥq.position t) i=0
    change (M*ᵥq.acceleration t) i= -(K*ᵥq.position t) i at he
    linarith
  · intro h t ht i
    have he := congrFun (h t ht) i
    change (M*ᵥq.acceleration t) i+(K*ᵥq.position t) i=0 at he
    change HasDerivAt (fun s => (M*ᵥq.velocity s) i) (-(K*ᵥq.position t) i) t
    convert hd t i using 1 <;> linarith

theorem diagonal_law {n} (m k : Vec n) (q : Motion n) :
    Law (Matrix.diagonal m) (Matrix.diagonal k) q ↔
      ∀ t i, m i*q.acceleration t i+k i*q.position t i=0 := by
  constructor
  · intro h t i
    simpa only [Pi.add_apply,Pi.zero_apply,mulVec_diagonal] using congrFun (h t) i
  · intro h t
    ext i
    simpa only [Pi.add_apply,Pi.zero_apply,mulVec_diagonal] using h t i

theorem diagonal_quadratic {n} (m : Vec n) (x : Vec n) :
    quadratic (Matrix.diagonal m) x=∑ i, (m i/2)*(x i)^2 := by
  simp only [quadratic,dotProduct,mulVec_diagonal,Finset.sum_div]
  apply Finset.sum_congr rfl
  intro i _
  ring

theorem quadratic_congruence {n} (A W : Mat n) (x : Vec n) :
    quadratic A (W*ᵥx)=quadratic (W.transpose*A*W) x := by
  simp only [quadratic,← mulVec_mulVec]
  rw [dotProduct_transpose_mulVec W x (A*ᵥ(W*ᵥx))]
  rw [dotProduct_comm]

/-- The textbook amplitude/phase form includes the zero-amplitude case. -/
theorem amplitude_phase (A B : ℝ) : ∃ C φ : ℝ, 0≤C ∧
    ∀ θ : ℝ, A*Real.cos θ+B*Real.sin θ=C*Real.cos (θ+φ) := by
  let z : ℂ := ⟨A,-B⟩
  refine ⟨‖z‖,Complex.arg z,norm_nonneg _,?_⟩
  intro θ
  have hc := Complex.norm_mul_cos_arg z
  have hs := Complex.norm_mul_sin_arg z
  change ‖z‖*Real.cos (Complex.arg z)=A at hc
  change ‖z‖*Real.sin (Complex.arg z)= -B at hs
  rw [Real.cos_add]
  calc
    A*Real.cos θ+B*Real.sin θ=
        (‖z‖*Real.cos z.arg)*Real.cos θ-(‖z‖*Real.sin z.arg)*Real.sin θ := by rw [hc,hs]; ring
    _=_ := by ring

def energy {n} (M K : Mat n) (q : Motion n) (t : ℝ) :=
  quadratic M (q.velocity t)+quadratic K (q.position t)

theorem energy_derivative {n} (M K : Mat n) (hM : M.transpose=M) (hK : K.transpose=K)
    (q : Motion n) (law : Law M K q) (t : ℝ) : HasDerivAt (energy M K q) 0 t := by
  have hh := (quadratic_derivative M hM q.velocity q.acceleration q.velocity_derivative t).add
    (quadratic_derivative K hK q.position q.velocity q.position_derivative t)
  convert hh using 1
  · rfl
  · rw [symmetric_pairing M hM (q.acceleration t) (q.velocity t),← dotProduct_add,law t,dotProduct_zero]

theorem energy_conservation {n} (M K : Mat n) (hM : M.transpose=M) (hK : K.transpose=K)
    (q : Motion n) (law : Law M K q) (a b : ℝ) :
    ∀ t ∈ Set.Icc a b, energy M K q t=energy M K q a := by
  apply constant_of_has_deriv_right_zero
  · intro t _
    exact (energy_derivative M K hM hK q law t).continuousAt.continuousWithinAt
  · intro t _
    exact (energy_derivative M K hM hK q law t).hasDerivWithinAt

def mode {n} (e : Vec n) (ω A B : ℝ) : Motion n where
  position t i := e i*(A*Real.cos (ω*t)+B*Real.sin (ω*t))
  velocity t i := e i*(-A*ω*Real.sin (ω*t)+B*ω*Real.cos (ω*t))
  acceleration t i := -ω^2*(e i*(A*Real.cos (ω*t)+B*Real.sin (ω*t)))
  position_derivative t i := by
    have hc := ((hasDerivAt_id t).const_mul ω).cos
    have hs := ((hasDerivAt_id t).const_mul ω).sin
    convert ((hc.const_mul A).add (hs.const_mul B)).const_mul (e i) using 1
    · funext s; rfl
    · simp only [id_eq,mul_one]
      ring
  velocity_derivative t i := by
    have hc := ((hasDerivAt_id t).const_mul ω).cos
    have hs := ((hasDerivAt_id t).const_mul ω).sin
    convert ((hs.const_mul (-A*ω)).add (hc.const_mul (B*ω))).const_mul (e i) using 1
    · funext s; rfl
    · simp only [id_eq,mul_one]
      ring

theorem mode_initial {n} (e : Vec n) (ω A B : ℝ) :
    (mode e ω A B).position 0=(fun i => A*e i) ∧
    (mode e ω A B).velocity 0=(fun i => ω*B*e i) := by
  constructor <;> ext i <;> simp [mode] <;> ring

theorem mode_law {n} (M K : Mat n) (e : Vec n) (ω A B : ℝ)
    (eigen : K*ᵥe=ω^2 • (M*ᵥe)) : Law M K (mode e ω A B) := by
  intro t
  ext i
  have he := congrFun eigen i
  simp only [mulVec,dotProduct,Pi.smul_apply,smul_eq_mul] at he
  simp only [mode,mulVec,dotProduct,Pi.add_apply,Pi.zero_apply]
  simp_rw [show ∀ j, M i j*(-ω^2*(e j*(A*Real.cos (ω*t)+B*Real.sin (ω*t))))=
    -ω^2*(M i j*e j)*(A*Real.cos (ω*t)+B*Real.sin (ω*t)) by intro j; ring]
  simp_rw [show ∀ j, K i j*(e j*(A*Real.cos (ω*t)+B*Real.sin (ω*t)))=
    (K i j*e j)*(A*Real.cos (ω*t)+B*Real.sin (ω*t)) by intro j; ring]
  rw [← Finset.sum_mul,← Finset.mul_sum,← Finset.sum_mul,he]
  ring

def superposition {n k} (q : Fin k → Motion n) : Motion n where
  position t i := ∑ j, (q j).position t i
  velocity t i := ∑ j, (q j).velocity t i
  acceleration t i := ∑ j, (q j).acceleration t i
  position_derivative t i := by
    convert HasDerivAt.sum (u := Finset.univ) (fun j _ => (q j).position_derivative t i) using 1
    funext s
    simp [Finset.sum_apply]
  velocity_derivative t i := by
    convert HasDerivAt.sum (u := Finset.univ) (fun j _ => (q j).velocity_derivative t i) using 1
    funext s
    simp [Finset.sum_apply]

theorem superposition_law {n k} (M K : Mat n) (q : Fin k → Motion n)
    (law : ∀ j, Law M K (q j)) : Law M K (superposition q) := by
  intro t
  ext i
  have h (j : Fin k) := congrFun (law j t) i
  simp only [Pi.add_apply,Pi.zero_apply] at h
  simp only [superposition,mulVec,dotProduct,Pi.add_apply,Pi.zero_apply,Finset.mul_sum]
  conv_lhs =>
    lhs
    rw [Finset.sum_comm]
  conv_lhs =>
    rhs
    rw [Finset.sum_comm]
  rw [← Finset.sum_add_distrib]
  exact Finset.sum_eq_zero (fun j _ => h j)

theorem eigen_orthogonality {n} (M K : Mat n) (hM : M.transpose=M) (hK : K.transpose=K)
    (u v : Vec n) (α β : ℝ) (hu : K*ᵥu=α • (M*ᵥu)) (hv : K*ᵥv=β • (M*ᵥv))
    (hne : α ≠ β) : u ⬝ᵥ (M*ᵥv)=0 := by
  have hs := symmetric_pairing K hK u v
  rw [hu,hv,dotProduct_smul,dotProduct_smul,symmetric_pairing M hM v u] at hs
  simp only [smul_eq_mul] at hs
  apply (mul_eq_zero.mp (show (α-β)*(u ⬝ᵥ (M*ᵥv))=0 by nlinarith)).resolve_left
  exact sub_ne_zero.mpr hne

theorem eigenvalue_positive {n} (M K : Mat n) (e : Vec n) (ω2 : ℝ)
    (hm : 0<e ⬝ᵥ (M*ᵥe)) (hk : 0<e ⬝ᵥ (K*ᵥe))
    (he : K*ᵥe=ω2 • (M*ᵥe)) : 0<ω2 := by
  rw [he,dotProduct_smul] at hk
  simp only [smul_eq_mul] at hk
  exact pos_of_mul_pos_left hk hm.le

/-- A complete orthogonal spectral resolution. This constructor derives the
basis from symmetry, rather than accepting a claimed list of normal modes.
For a rigid inertia matrix it is the principal-axis theorem (O(n) basis). -/
theorem principal_axes {n} (K : Mat n) (symmetric : K.transpose=K) :
    ∃ (Q : Mat n) (lambda : Vec n), Q.transpose*Q=1 ∧ Q*Q.transpose=1 ∧
      K*Q=Q*Matrix.diagonal lambda := by
  have hK : K.IsHermitian := by simpa [Matrix.IsHermitian] using symmetric
  let Q : Mat n := hK.eigenvectorUnitary
  refine ⟨Q,hK.eigenvalues,?_,?_,?_⟩
  · simpa [Q,Matrix.star_eq_conjTranspose] using Unitary.coe_star_mul_self hK.eigenvectorUnitary
  · simpa [Q,Matrix.star_eq_conjTranspose] using Unitary.coe_mul_star_self hK.eigenvectorUnitary
  · ext i j
    have he := congrFun (hK.mulVec_eigenvectorBasis j) i
    rw [Matrix.mul_diagonal]
    simpa [Q,Matrix.mulVec,dotProduct,Matrix.mul_apply,
      Matrix.IsHermitian.eigenvectorUnitary_apply,smul_eq_mul,mul_comm] using he

theorem positive_principal_axes {n} (K : Mat n) (positive : K.PosDef) :
    ∃ (Q : Mat n) (lambda : Vec n), Q.transpose*Q=1 ∧ Q*Q.transpose=1 ∧
      K*Q=Q*Matrix.diagonal lambda ∧ (∀ i, 0<lambda i) := by
  let hK := positive.isHermitian
  let Q : Mat n := hK.eigenvectorUnitary
  refine ⟨Q,hK.eigenvalues,?_,?_,?_,?_⟩
  · simpa [Q,Matrix.star_eq_conjTranspose] using Unitary.coe_star_mul_self hK.eigenvectorUnitary
  · simpa [Q,Matrix.star_eq_conjTranspose] using Unitary.coe_mul_star_self hK.eigenvectorUnitary
  · ext i j
    have he := congrFun (hK.mulVec_eigenvectorBasis j) i
    rw [Matrix.mul_diagonal]
    simpa [Q,Matrix.mulVec,dotProduct,Matrix.mul_apply,
      Matrix.IsHermitian.eigenvectorUnitary_apply,smul_eq_mul,mul_comm] using he
  · exact positive.eigenvalues_pos

theorem complete_modal_initial {n} (Q : Mat n) (orthogonal : Q*Q.transpose=1)
    (omega : Vec n) (nonzero : ∀ i, omega i ≠ 0) (q0 v0 : Vec n) :
    let q := superposition (fun j => mode (fun i => Q i j) (omega j)
      ((Q.transpose*ᵥq0) j) (((Q.transpose*ᵥv0) j)/omega j))
    q.position 0=q0 ∧ q.velocity 0=v0 := by
  constructor <;> ext i
  · simp only [superposition,mode,mul_zero,Real.cos_zero,Real.sin_zero,mul_one,add_zero]
    change (Q*ᵥ(Q.transpose*ᵥq0)) i=q0 i
    rw [mulVec_mulVec,orthogonal,one_mulVec]
  · simp only [superposition,mode,mul_zero,Real.cos_zero,Real.sin_zero,mul_one,zero_add,add_zero]
    simp_rw [div_mul_cancel₀ _ (nonzero _)]
    change (Q*ᵥ(Q.transpose*ᵥv0)) i=v0 i
    rw [mulVec_mulVec,orthogonal,one_mulVec]

/-- Every initial state admits a complete real normal-mode realization when
the mass matrix is m times identity and the stiffness matrix is positive.
General positive mass metrics require a separate whitening construction. -/
theorem complete_normal_motion {n} (m : ℝ) (hm : 0<m) (K : Mat n) (hK : K.PosDef)
    (q0 v0 : Vec n) :
    ∃ q : Motion n, Law (Matrix.diagonal (fun _ => m)) K q ∧
      q.position 0=q0 ∧ q.velocity 0=v0 := by
  obtain ⟨Q,lambda,hleft,hright,heigen,hpos⟩ := positive_principal_axes K hK
  let omega : Vec n := fun i => Real.sqrt (lambda i/m)
  have hsq (i) : (omega i)^2=lambda i/m := Real.sq_sqrt (le_of_lt (div_pos (hpos i) hm))
  have hn (i) : omega i ≠ 0 := ne_of_gt (Real.sqrt_pos.mpr (div_pos (hpos i) hm))
  let q := superposition (fun j => mode (fun i => Q i j) (omega j)
    ((Q.transpose*ᵥq0) j) (((Q.transpose*ᵥv0) j)/omega j))
  refine ⟨q,?_,complete_modal_initial Q hright omega hn q0 v0⟩
  apply superposition_law
  intro j
  apply mode_law
  ext i
  have he := congrFun (congrFun heigen i) j
  simp only [Matrix.mul_diagonal] at he
  simp only [Pi.smul_apply,smul_eq_mul]
  rw [Matrix.diagonal_const_mulVec]
  change (∑ k, K i k*Q k j)=omega j^2*(m*Q i j)
  rw [← Matrix.mul_apply,he,hsq]
  field_simp

theorem quadratic_nonnegative {n} (M : Mat n) (positive : M.PosDef) (x : Vec n) :
    0≤quadratic M x := by
  apply div_nonneg _ (by norm_num)
  simpa using positive.posSemidef.dotProduct_mulVec_nonneg x

theorem quadratic_zero {n} (M : Mat n) (positive : M.PosDef) (x : Vec n)
    (zero : quadratic M x=0) : x=0 := by
  by_contra hn
  have hp : 0<x ⬝ᵥ (M*ᵥx) := by simpa using positive.dotProduct_mulVec_pos hn
  dsimp [quadratic] at zero
  linarith

def difference {n} (q r : Motion n) : Motion n where
  position t := q.position t-r.position t
  velocity t := q.velocity t-r.velocity t
  acceleration t := q.acceleration t-r.acceleration t
  position_derivative t i := (q.position_derivative t i).sub (r.position_derivative t i)
  velocity_derivative t i := (q.velocity_derivative t i).sub (r.velocity_derivative t i)

theorem difference_law {n} (M K : Mat n) (q r : Motion n)
    (hq : Law M K q) (hr : Law M K r) : Law M K (difference q r) := by
  intro t
  simp only [difference,mulVec_sub]
  have hz := sub_eq_zero.mpr ((hq t).trans (hr t).symm)
  convert hz using 1 <;> abel

/-- Every positive mass/stiffness system has at most one motion with given
initial data. The energy of the difference proves uniqueness. -/
theorem motion_unique {n} (M K : Mat n) (hM : M.PosDef) (hK : K.PosDef)
    (q r : Motion n) (hq : Law M K q) (hr : Law M K r)
    (a b : ℝ) (initial_q : q.position a=r.position a)
    (initial_v : q.velocity a=r.velocity a) :
    ∀ t ∈ Set.Icc a b, q.position t=r.position t ∧ q.velocity t=r.velocity t := by
  have hMs : M.transpose=M := by simpa [Matrix.IsHermitian] using hM.isHermitian
  have hKs : K.transpose=K := by simpa [Matrix.IsHermitian] using hK.isHermitian
  intro t ht
  have he := energy_conservation M K hMs hKs (difference q r) (difference_law M K q r hq hr) a b t ht
  have h0 : energy M K (difference q r) a=0 := by
    simp [energy,quadratic,difference,initial_q,initial_v]
  rw [h0] at he
  have hp := quadratic_nonnegative K hK ((difference q r).position t)
  have hv := quadratic_nonnegative M hM ((difference q r).velocity t)
  have hqp := quadratic_zero K hK ((difference q r).position t) (by dsimp [energy] at he; linarith)
  have hqv := quadratic_zero M hM ((difference q r).velocity t) (by dsimp [energy] at he; linarith)
  exact ⟨sub_eq_zero.mp hqp,sub_eq_zero.mp hqv⟩

theorem motion_unique_global {n} (M K : Mat n) (hM : M.PosDef) (hK : K.PosDef)
    (q r : Motion n) (hq : Law M K q) (hr : Law M K r)
    (initial_q : q.position 0=r.position 0) (initial_v : q.velocity 0=r.velocity 0) :
    ∀ t, q.position t=r.position t ∧ q.velocity t=r.velocity t := by
  have hMs : M.transpose=M := by simpa [Matrix.IsHermitian] using hM.isHermitian
  have hKs : K.transpose=K := by simpa [Matrix.IsHermitian] using hK.isHermitian
  let E := energy M K (difference q r)
  have hd (t : ℝ) : HasDerivAt E 0 t :=
    energy_derivative M K hMs hKs _ (difference_law M K q r hq hr) t
  have h0 : E 0=0 := by simp [E,energy,quadratic,difference,initial_q,initial_v]
  intro t
  have he := is_const_of_deriv_eq_zero (fun t => (hd t).differentiableAt)
    (fun t => (hd t).deriv) t 0
  rw [h0] at he
  have hp := quadratic_nonnegative K hK ((difference q r).position t)
  have hv := quadratic_nonnegative M hM ((difference q r).velocity t)
  have hqp := quadratic_zero K hK ((difference q r).position t) (by dsimp [E,energy] at he; linarith)
  have hqv := quadratic_zero M hM ((difference q r).velocity t) (by dsimp [E,energy] at he; linarith)
  exact ⟨sub_eq_zero.mp hqp,sub_eq_zero.mp hqv⟩

/-- Independent normal coordinates, allowing a different frequency in each
coordinate and arbitrary initial position and velocity. -/
def diagonalMotion {n} (omega A B : Vec n) : Motion n where
  position t i := A i*Real.cos (omega i*t)+B i*Real.sin (omega i*t)
  velocity t i := -A i*omega i*Real.sin (omega i*t)+B i*omega i*Real.cos (omega i*t)
  acceleration t i := -(omega i)^2*(A i*Real.cos (omega i*t)+B i*Real.sin (omega i*t))
  position_derivative t i := by
    have hc := ((hasDerivAt_id t).const_mul (omega i)).cos
    have hs := ((hasDerivAt_id t).const_mul (omega i)).sin
    convert (hc.const_mul (A i)).add (hs.const_mul (B i)) using 1
    · funext s; rfl
    · simp only [id_eq,mul_one]; ring
  velocity_derivative t i := by
    have hc := ((hasDerivAt_id t).const_mul (omega i)).cos
    have hs := ((hasDerivAt_id t).const_mul (omega i)).sin
    convert (hs.const_mul (-A i*omega i)).add (hc.const_mul (B i*omega i)) using 1
    · funext s; rfl
    · simp only [id_eq,mul_one]; ring

theorem diagonal_motion_law {n} (m k omega A B : Vec n)
    (freq : ∀ i, k i=m i*(omega i)^2) :
    Law (Matrix.diagonal m) (Matrix.diagonal k) (diagonalMotion omega A B) := by
  rw [diagonal_law]
  intro t i
  simp only [diagonalMotion,freq i]
  ring

theorem diagonal_motion_initial {n} (omega : Vec n) (hn : ∀ i, omega i ≠ 0) (q0 v0 : Vec n) :
    (diagonalMotion omega q0 (fun i => v0 i/omega i)).position 0=q0 ∧
    (diagonalMotion omega q0 (fun i => v0 i/omega i)).velocity 0=v0 := by
  constructor <;> ext i <;> simp [diagonalMotion,hn]

/-- Every solution of positive independent oscillator equations has the
textbook amplitude/phase form, for every real time. Completeness follows
from actual initial data and uniqueness, not an assumed expansion. -/
theorem diagonal_general_solution {n} (m k : Vec n)
    (hm : ∀ i, 0<m i) (hk : ∀ i, 0<k i) (q : Motion n)
    (law : Law (Matrix.diagonal m) (Matrix.diagonal k) q) :
    ∃ C phi : Vec n, (∀ i, 0≤C i) ∧ ∀ t i,
      q.position t i=C i*Real.cos (Real.sqrt (k i/m i)*t+phi i) := by
  let omega : Vec n := fun i => Real.sqrt (k i/m i)
  have hw (i) : omega i ≠ 0 := ne_of_gt (Real.sqrt_pos.mpr (div_pos (hk i) (hm i)))
  have hsq (i) : (omega i)^2=k i/m i := Real.sq_sqrt (div_pos (hk i) (hm i)).le
  have hfreq (i) : k i=m i*(omega i)^2 := by rw [hsq]; field_simp [ne_of_gt (hm i)]
  let r := diagonalMotion omega (q.position 0) (fun i => q.velocity 0 i/omega i)
  have hr := diagonal_motion_law m k omega (q.position 0) (fun i => q.velocity 0 i/omega i) hfreq
  obtain ⟨hpos,hvel⟩ := diagonal_motion_initial omega hw (q.position 0) (q.velocity 0)
  have hu := motion_unique_global _ _ (Matrix.posDef_diagonal_iff.mpr hm)
    (Matrix.posDef_diagonal_iff.mpr hk) q r law hr hpos.symm hvel.symm
  have hex (i : Fin n) := amplitude_phase (q.position 0 i) (q.velocity 0 i/omega i)
  choose C phi hC hphi using hex
  refine ⟨C,phi,hC,?_⟩
  intro t i
  rw [congrFun (hu t).1 i]
  exact hphi i (omega i*t)

/-- Construct an invertible real mass-whitening transformation from the
positive spectral theorem; the matrices and both inverse laws are explicit. -/
theorem mass_whitening {n} (M : Mat n) (hM : M.PosDef) :
    ∃ W V : Mat n, W*V=1 ∧ V*W=1 ∧ W.transpose*M*W=1 := by
  obtain ⟨Q,lambda,hleft,hright,heigen,hpos⟩ := positive_principal_axes M hM
  let s : Vec n := fun i => Real.sqrt (lambda i)
  let D : Mat n := Matrix.diagonal (fun i => (s i)⁻¹)
  let R : Mat n := Matrix.diagonal s
  have hn (i) : s i ≠ 0 := ne_of_gt (Real.sqrt_pos.mpr (hpos i))
  have hs (i) : s i^2=lambda i := Real.sq_sqrt (hpos i).le
  have hdr : D*R=1 := by
    rw [Matrix.diagonal_mul_diagonal]
    ext i j
    simp [D,R,Matrix.diagonal_mul_diagonal,hn]
  have hrd : R*D=1 := by
    change Matrix.diagonal s*Matrix.diagonal (fun i => (s i)⁻¹)=1
    rw [Matrix.diagonal_mul_diagonal]
    ext i j
    by_cases hij : i=j
    · subst j; simp [hn]
    · simp [hij]
  refine ⟨Q*D,R*Q.transpose,?_,?_,?_⟩
  · calc
      (Q*D)*(R*Q.transpose)=Q*(D*R)*Q.transpose := by simp only [Matrix.mul_assoc]
      _=1 := by rw [hdr,Matrix.mul_one,hright]
  · calc
      (R*Q.transpose)*(Q*D)=R*(Q.transpose*Q)*D := by simp only [Matrix.mul_assoc]
      _=1 := by rw [hleft,Matrix.mul_one,hrd]
  · calc
      (Q*D).transpose*M*(Q*D)=D*(Q.transpose*(M*Q))*D := by
        simp only [transpose_mul,diagonal_transpose,Matrix.mul_assoc,D]
      _=D*(Q.transpose*(Q*Matrix.diagonal lambda))*D := by rw [heigen]
      _=D*Matrix.diagonal lambda*D := by rw [← Matrix.mul_assoc Q.transpose,hleft,Matrix.one_mul]
      _=1 := by
        ext i j
        by_cases hij : i=j
        · subst j
          simp only [D,Matrix.diagonal_mul_diagonal,diagonal_apply_eq]
          rw [← hs i]
          simp only [Matrix.one_apply_eq]
          field_simp [hn i]
        · simp [D,Matrix.diagonal_mul_diagonal,hij]

def transform {n} (W : Mat n) (q : Motion n) : Motion n where
  position t := W*ᵥq.position t
  velocity t := W*ᵥq.velocity t
  acceleration t := W*ᵥq.acceleration t
  position_derivative t i := by
    convert HasDerivAt.sum (u := Finset.univ) (fun j _ => (q.position_derivative t j).const_mul (W i j)) using 1
    · funext s; simp [mulVec,dotProduct,Finset.sum_apply]
    · rfl
  velocity_derivative t i := by
    convert HasDerivAt.sum (u := Finset.univ) (fun j _ => (q.velocity_derivative t j).const_mul (W i j)) using 1
    · funext s; simp [mulVec,dotProduct,Finset.sum_apply]
    · rfl

/-- A single invertible coordinate change simultaneously diagonalizes
positive mass and stiffness. It returns both inverses and both congruences,
not just a collection of proposed eigenvectors. -/
theorem simultaneous_diagonalization {n} (M K : Mat n) (hM : M.PosDef) (hK : K.PosDef) :
    ∃ (S T : Mat n) (lambda : Vec n), S*T=1 ∧ T*S=1 ∧
      S.transpose*M*S=1 ∧ S.transpose*K*S=Matrix.diagonal lambda ∧
      (∀ i, 0<lambda i) := by
  obtain ⟨W,V,hwv,hvw,hwhite⟩ := mass_whitening M hM
  have hinj : Function.Injective W.mulVec := by
    intro x y he
    have hh := congrArg (fun z => V*ᵥz) he
    simpa only [mulVec_mulVec,hvw,one_mulVec] using hh
  have hk : (W.transpose*K*W).PosDef := by
    simpa using hK.conjTranspose_mul_mul_same hinj
  obtain ⟨Q,lambda,hleft,hright,heigen,hpos⟩ := positive_principal_axes _ hk
  refine ⟨W*Q,Q.transpose*V,lambda,?_,?_,?_,?_,hpos⟩
  · calc
      (W*Q)*(Q.transpose*V)=W*(Q*Q.transpose)*V := by simp only [Matrix.mul_assoc]
      _=1 := by rw [hright,Matrix.mul_one,hwv]
  · calc
      (Q.transpose*V)*(W*Q)=Q.transpose*(V*W)*Q := by simp only [Matrix.mul_assoc]
      _=1 := by rw [hvw,Matrix.mul_one,hleft]
  · calc
      (W*Q).transpose*M*(W*Q)=Q.transpose*(W.transpose*M*W)*Q := by
        simp only [transpose_mul,Matrix.mul_assoc]
      _=1 := by rw [hwhite,Matrix.mul_one,hleft]
  · calc
      (W*Q).transpose*K*(W*Q)=Q.transpose*((W.transpose*K*W)*Q) := by
        simp only [transpose_mul,Matrix.mul_assoc]
      _=Q.transpose*(Q*Matrix.diagonal lambda) := by rw [heigen]
      _=Matrix.diagonal lambda := by rw [← Matrix.mul_assoc,hleft,Matrix.one_mul]

/-- Exact coordinate transport, with invertibility checked explicitly. -/
theorem transformed_law {n} (M K S T : Mat n) (hST : S*T=1) (q : Motion n) :
    Law M K (transform S q) ↔ Law (S.transpose*M*S) (S.transpose*K*S) q := by
  have hinj : Function.Injective S.transpose.mulVec := by
    intro x y he
    have hh := congrArg (fun z => T.transpose*ᵥz) he
    have hi : T.transpose*S.transpose=1 := by rw [← transpose_mul,hST,transpose_one]
    simpa only [mulVec_mulVec,hi,one_mulVec] using hh
  constructor
  · intro h t
    have he := congrArg (fun x => S.transpose*ᵥx) (h t)
    simpa [transform,mulVec_add,mulVec_mulVec,Matrix.mul_assoc] using he
  · intro h t
    apply hinj
    simpa [transform,mulVec_add,mulVec_mulVec,Matrix.mul_assoc] using h t

theorem decoupled_law {n} (M K S T : Mat n) (lambda : Vec n)
    (hST : S*T=1) (hm : S.transpose*M*S=1)
    (hk : S.transpose*K*S=Matrix.diagonal lambda) (q : Motion n) :
    Law M K (transform S q) ↔
      ∀ t i, q.acceleration t i+lambda i*q.position t i=0 := by
  rw [transformed_law M K S T hST,hm,hk]
  have h := diagonal_law (fun _ : Fin n => (1:ℝ)) lambda q
  simpa only [Matrix.diagonal_one,one_mul] using h

/-- Simultaneous congruence gives the actual sum of independent oscillator
Lagrangians, with unit modal masses and positive modal stiffnesses. -/
theorem diagonal_lagrangian {n} (M K S : Mat n) (lambda : Vec n)
    (hm : S.transpose*M*S=1) (hk : S.transpose*K*S=Matrix.diagonal lambda)
    (x v : Vec n) :
    quadratic M (S*ᵥv)-quadratic K (S*ᵥx)=
      ∑ i, ((v i)^2/2-(lambda i/2)*(x i)^2) := by
  rw [quadratic_congruence,quadratic_congruence,hm,hk]
  rw [show (1 : Mat n)=Matrix.diagonal (fun _ => 1) from (Matrix.diagonal_one).symm]
  simp only [diagonal_quadratic,← Finset.sum_sub_distrib]
  apply Finset.sum_congr rfl
  intro i _
  ring

/-- Complete normal coordinates for every motion of the original coupled
system. The same invertible transformation simultaneously diagonalizes
T,V and expresses every solution in amplitude/phase form. -/
theorem general_modal_solution {n} (M K : Mat n) (hM : M.PosDef) (hK : K.PosDef)
    (q : Motion n) (law : Law M K q) :
    ∃ (S T : Mat n) (lambda C phi : Vec n), S*T=1 ∧ T*S=1 ∧
      S.transpose*M*S=1 ∧ S.transpose*K*S=Matrix.diagonal lambda ∧
      (∀ i, 0<lambda i) ∧ (∀ i, 0≤C i) ∧ ∀ t i,
      (T*ᵥq.position t) i=C i*Real.cos (Real.sqrt (lambda i)*t+phi i) := by
  obtain ⟨S,T,lambda,hST,hTS,hm,hk,hpos⟩ := simultaneous_diagonalization M K hM hK
  let y := transform T q
  have hy : Law M K (transform S y) := by
    intro t
    simpa only [y,transform,mulVec_mulVec,hST,one_mulVec] using law t
  have hd := (transformed_law M K S T hST y).mp hy
  rw [hm,hk] at hd
  have hd' : Law (Matrix.diagonal (fun _ => 1)) (Matrix.diagonal lambda) y := by
    simpa only [Matrix.diagonal_one] using hd
  obtain ⟨C,phi,hC,hsol⟩ := diagonal_general_solution (fun _ => 1) lambda
    (fun _ => by norm_num) hpos y hd'
  refine ⟨S,T,lambda,C,phi,hST,hTS,hm,hk,hpos,hC,?_⟩
  intro t i
  simpa only [y,transform,div_one] using hsol t i

/-- Existence for arbitrary positive real mass and stiffness matrices, with
all initial coordinates recovered after actual mass whitening. -/
theorem general_normal_motion {n} (M K : Mat n) (hM : M.PosDef) (hK : K.PosDef)
    (q0 v0 : Vec n) : ∃ q : Motion n, Law M K q ∧ q.position 0=q0 ∧ q.velocity 0=v0 := by
  obtain ⟨W,V,hwv,hvw,hwhite⟩ := mass_whitening M hM
  have hinj : Function.Injective W.mulVec := by
    intro x y he
    have hh := congrArg (fun z => V*ᵥz) he
    simpa only [mulVec_mulVec,hvw,one_mulVec] using hh
  have hk : (W.transpose*K*W).PosDef := by
    simpa using hK.conjTranspose_mul_mul_same hinj
  obtain ⟨y,hy,hq,hv⟩ := complete_normal_motion 1 (by norm_num) (W.transpose*K*W) hk
    (V*ᵥq0) (V*ᵥv0)
  refine ⟨transform W y,?_,?_,?_⟩
  · intro t
    have hc := hy t
    have hwt : Function.Injective W.transpose.mulVec := by
      intro x z he
      have hh := congrArg (fun u => V.transpose*ᵥu) he
      have hi : V.transpose*W.transpose=1 := by rw [← transpose_mul,hwv,transpose_one]
      simpa only [mulVec_mulVec,hi,one_mulVec] using hh
    apply hwt
    simp only [mulVec_zero,transform,mulVec_add,mulVec_mulVec]
    have he : W.transpose*(M*W)=1 := by simpa only [Matrix.mul_assoc] using hwhite
    rw [he,one_mulVec]
    simpa [Matrix.diagonal_one,one_mulVec,Matrix.mul_assoc] using hc
  · simp only [transform,hq,mulVec_mulVec,hwv,one_mulVec]
  · simp only [transform,hv,mulVec_mulVec,hwv,one_mulVec]

/-- Symmetric stiffness need not be positive. These normal coordinates
include oscillatory, zero and unstable modes in the same mass metric. -/
theorem symmetric_simultaneous_diagonalization {n} (M K : Mat n)
    (hM : M.PosDef) (hK : K.transpose=K) :
    ∃ (S T : Mat n) (lambda : Vec n), S*T=1 ∧ T*S=1 ∧
      S.transpose*M*S=1 ∧ S.transpose*K*S=Matrix.diagonal lambda := by
  obtain ⟨W,V,hwv,hvw,hwhite⟩ := mass_whitening M hM
  have hk : (W.transpose*K*W).transpose=W.transpose*K*W := by
    simp only [transpose_mul,transpose_transpose,hK,Matrix.mul_assoc]
  obtain ⟨Q,lambda,hleft,hright,heigen⟩ := principal_axes _ hk
  refine ⟨W*Q,Q.transpose*V,lambda,?_,?_,?_,?_⟩
  · calc
      (W*Q)*(Q.transpose*V)=W*(Q*Q.transpose)*V := by simp only [Matrix.mul_assoc]
      _=1 := by rw [hright,Matrix.mul_one,hwv]
  · calc
      (Q.transpose*V)*(W*Q)=Q.transpose*(V*W)*Q := by simp only [Matrix.mul_assoc]
      _=1 := by rw [hvw,Matrix.mul_one,hleft]
  · calc
      (W*Q).transpose*M*(W*Q)=Q.transpose*(W.transpose*M*W)*Q := by
        simp only [transpose_mul,Matrix.mul_assoc]
      _=1 := by rw [hwhite,Matrix.mul_one,hleft]
  · calc
      (W*Q).transpose*K*(W*Q)=Q.transpose*((W.transpose*K*W)*Q) := by
        simp only [transpose_mul,Matrix.mul_assoc]
      _=Q.transpose*(Q*Matrix.diagonal lambda) := by rw [heigen]
      _=Matrix.diagonal lambda := by rw [← Matrix.mul_assoc,hleft,Matrix.one_mul]

/-- A zero mode retains arbitrary initial velocity as affine drift. -/
def affineMotion {n} (x v : Vec n) : Motion n where
  position t i := x i+v i*t
  velocity _ := v
  acceleration _ := 0
  position_derivative t i := by
    simpa using ((hasDerivAt_id t).const_mul (v i)).const_add (x i)
  velocity_derivative t i := hasDerivAt_const t (v i)

/-- Negative stiffness has real hyperbolic modes with actual derivatives. -/
def hyperbolicMotion {n} (omega A B : Vec n) : Motion n where
  position t i := A i*Real.cosh (omega i*t)+B i*Real.sinh (omega i*t)
  velocity t i := A i*omega i*Real.sinh (omega i*t)+B i*omega i*Real.cosh (omega i*t)
  acceleration t i := (omega i)^2*(A i*Real.cosh (omega i*t)+B i*Real.sinh (omega i*t))
  position_derivative t i := by
    have hc := ((hasDerivAt_id t).const_mul (omega i)).cosh
    have hs := ((hasDerivAt_id t).const_mul (omega i)).sinh
    convert (hc.const_mul (A i)).add (hs.const_mul (B i)) using 1
    · funext s; rfl
    · simp only [id_eq,mul_one]; ring
  velocity_derivative t i := by
    have hc := ((hasDerivAt_id t).const_mul (omega i)).cosh
    have hs := ((hasDerivAt_id t).const_mul (omega i)).sinh
    convert (hs.const_mul (A i*omega i)).add (hc.const_mul (B i*omega i)) using 1
    · funext s; rfl
    · simp only [id_eq,mul_one]; ring

def spectralCoordinate (lambda x v : ℝ) : Motion 1 :=
  if 0<lambda then diagonalMotion (fun _ => Real.sqrt lambda) (fun _ => x)
    (fun _ => v/Real.sqrt lambda)
  else if lambda=0 then affineMotion (fun _ => x) (fun _ => v)
  else hyperbolicMotion (fun _ => Real.sqrt (-lambda)) (fun _ => x)
    (fun _ => v/Real.sqrt (-lambda))

theorem spectral_coordinate_initial (lambda x v : ℝ) :
    (spectralCoordinate lambda x v).position 0 0=x ∧
    (spectralCoordinate lambda x v).velocity 0 0=v := by
  unfold spectralCoordinate
  split_ifs with hp hz
  · have hn := ne_of_gt (Real.sqrt_pos.mpr hp)
    simp [diagonalMotion,hn]
  · simp [affineMotion]
  · have hn := ne_of_gt (Real.sqrt_pos.mpr (show 0< -lambda by rcases lt_or_gt_of_ne hz with h | h <;> linarith))
    simp [hyperbolicMotion,hn]

theorem spectral_coordinate_law (lambda x v t : ℝ) :
    (spectralCoordinate lambda x v).acceleration t 0+
      lambda*(spectralCoordinate lambda x v).position t 0=0 := by
  unfold spectralCoordinate
  split_ifs with hp hz
  · simp only [diagonalMotion,Real.sq_sqrt hp.le]; ring
  · simp [affineMotion,hz]
  · have hn : 0≤ -lambda := by linarith
    simp only [hyperbolicMotion,Real.sq_sqrt hn]; ring

/-- Mixed-sign modes, selected by each derived eigenvalue's sign. -/
def spectralMotion {n} (lambda x v : Vec n) : Motion n where
  position t i := (spectralCoordinate (lambda i) (x i) (v i)).position t 0
  velocity t i := (spectralCoordinate (lambda i) (x i) (v i)).velocity t 0
  acceleration t i := (spectralCoordinate (lambda i) (x i) (v i)).acceleration t 0
  position_derivative t i := (spectralCoordinate (lambda i) (x i) (v i)).position_derivative t 0
  velocity_derivative t i := (spectralCoordinate (lambda i) (x i) (v i)).velocity_derivative t 0

theorem spectral_motion_initial {n} (lambda x v : Vec n) :
    (spectralMotion lambda x v).position 0=x ∧ (spectralMotion lambda x v).velocity 0=v := by
  constructor <;> ext i
  · exact (spectral_coordinate_initial (lambda i) (x i) (v i)).1
  · exact (spectral_coordinate_initial (lambda i) (x i) (v i)).2

theorem spectral_motion_law {n} (lambda x v : Vec n) :
    Law 1 (Matrix.diagonal lambda) (spectralMotion lambda x v) := by
  intro t
  ext i
  simpa only [one_mulVec,mulVec_diagonal,Pi.add_apply,Pi.zero_apply,spectralMotion] using
    spectral_coordinate_law (lambda i) (x i) (v i) t

/-- Uniqueness also holds for zero and negative stiffness. The actual
scalar phase field is bounded linear, so the ODE uniqueness theorem applies. -/
theorem diagonal_motion_unique {n} (lambda : Vec n) (q r : Motion n)
    (hq : Law 1 (Matrix.diagonal lambda) q) (hr : Law 1 (Matrix.diagonal lambda) r)
    (hx : q.position 0=r.position 0) (hv : q.velocity 0=r.velocity 0) :
    ∀ t, q.position t=r.position t ∧ q.velocity t=r.velocity t := by
  have he (i : Fin n) : (fun t => (q.position t i,q.velocity t i))=
      (fun t => (r.position t i,r.velocity t i)) := by
    let field : (ℝ × ℝ) →L[ℝ] (ℝ × ℝ) :=
      (ContinuousLinearMap.snd ℝ ℝ ℝ).prod ((-lambda i) • ContinuousLinearMap.fst ℝ ℝ ℝ)
    have hder (s : Motion n) (law : Law 1 (Matrix.diagonal lambda) s) (t : ℝ) :
        HasDerivAt (fun u => (s.position u i,s.velocity u i))
          (field (s.position t i,s.velocity t i)) t := by
      have hh := congrFun (law t) i
      simp only [one_mulVec,mulVec_diagonal,Pi.add_apply,Pi.zero_apply] at hh
      have ha : s.acceleration t i= -lambda i*s.position t i := by linarith
      convert (s.position_derivative t i).prodMk (s.velocity_derivative t i) using 1
      simp [field,ha]
    apply ODE_solution_unique_univ (v := fun _ => field) (s := fun _ => Set.univ) (t₀ := 0)
      (fun _ => field.lipschitzWith.lipschitzOnWith)
      (fun t => ⟨hder q hq t,Set.mem_univ _⟩)
      (fun t => ⟨hder r hr t,Set.mem_univ _⟩)
    simp [hx,hv]
  intro t
  constructor <;> ext i
  · exact congrArg Prod.fst (congrFun (he i) t)
  · exact congrArg Prod.snd (congrFun (he i) t)

theorem spectral_motion_complete {n} (lambda : Vec n) (q : Motion n)
    (law : Law 1 (Matrix.diagonal lambda) q) :
    ∀ t, q.position t=(spectralMotion lambda (q.position 0) (q.velocity 0)).position t ∧
      q.velocity t=(spectralMotion lambda (q.position 0) (q.velocity 0)).velocity t := by
  obtain ⟨hx,hv⟩ := spectral_motion_initial lambda (q.position 0) (q.velocity 0)
  exact diagonal_motion_unique lambda q _ law (spectral_motion_law _ _ _) hx.symm hv.symm

/-- Arbitrary symmetric stiffness, arbitrary initial data, positive mass. -/
theorem symmetric_normal_motion {n} (M K : Mat n) (hM : M.PosDef) (hK : K.transpose=K)
    (q0 v0 : Vec n) : ∃ q : Motion n, Law M K q ∧ q.position 0=q0 ∧ q.velocity 0=v0 := by
  obtain ⟨S,T,lambda,hST,hTS,hm,hk⟩ := symmetric_simultaneous_diagonalization M K hM hK
  let y := spectralMotion lambda (T*ᵥq0) (T*ᵥv0)
  obtain ⟨hx,hv⟩ := spectral_motion_initial lambda (T*ᵥq0) (T*ᵥv0)
  refine ⟨transform S y,?_,?_,?_⟩
  · apply (transformed_law M K S T hST y).mpr
    rw [hm,hk]
    exact spectral_motion_law _ _ _
  · simp only [transform,y,hx,mulVec_mulVec,hST,one_mulVec]
  · simp only [transform,y,hv,mulVec_mulVec,hST,one_mulVec]

/-- One derived coordinate system expresses every solution, including
all free drifts and the growing/decaying hyperbolic modes. -/
theorem symmetric_modal_solution {n} (M K : Mat n) (hM : M.PosDef) (hK : K.transpose=K)
    (q : Motion n) (law : Law M K q) :
    ∃ (S T : Mat n) (lambda : Vec n), S*T=1 ∧ T*S=1 ∧
      S.transpose*M*S=1 ∧ S.transpose*K*S=Matrix.diagonal lambda ∧ ∀ t,
      T*ᵥq.position t=(spectralMotion lambda (T*ᵥq.position 0) (T*ᵥq.velocity 0)).position t ∧
      T*ᵥq.velocity t=(spectralMotion lambda (T*ᵥq.position 0) (T*ᵥq.velocity 0)).velocity t := by
  obtain ⟨S,T,lambda,hST,hTS,hm,hk⟩ := symmetric_simultaneous_diagonalization M K hM hK
  let y := transform T q
  have hy : Law M K (transform S y) := by
    intro t
    simpa only [y,transform,mulVec_mulVec,hST,one_mulVec] using law t
  have hd := (transformed_law M K S T hST y).mp hy
  rw [hm,hk] at hd
  exact ⟨S,T,lambda,hST,hTS,hm,hk,spectral_motion_complete lambda y hd⟩

theorem symmetric_motion_unique {n} (M K : Mat n) (hM : M.PosDef) (hK : K.transpose=K)
    (q r : Motion n) (hq : Law M K q) (hr : Law M K r)
    (hx : q.position 0=r.position 0) (hv : q.velocity 0=r.velocity 0) :
    ∀ t, q.position t=r.position t ∧ q.velocity t=r.velocity t := by
  obtain ⟨S,T,lambda,hST,hTS,hm,hk⟩ := symmetric_simultaneous_diagonalization M K hM hK
  have hd (s : Motion n) (hs : Law M K s) :
      Law 1 (Matrix.diagonal lambda) (transform T s) := by
    rw [← hm,← hk,← transformed_law M K S T hST]
    intro t
    simpa only [transform,mulVec_mulVec,hST,one_mulVec] using hs t
  have hu := diagonal_motion_unique lambda (transform T q) (transform T r)
    (hd q hq) (hd r hr)
    (by simp only [transform,hx]) (by simp only [transform,hv])
  intro t
  constructor
  · have h := congrArg (fun z => S*ᵥz) (hu t).1
    simpa only [transform,mulVec_mulVec,hST,one_mulVec] using h
  · have h := congrArg (fun z => S*ᵥz) (hu t).2
    simpa only [transform,mulVec_mulVec,hST,one_mulVec] using h

/-- Nonnegative modal stiffness follows from semidefinite stiffness;
zero-frequency translations are retained. -/
theorem semidefinite_diagonalization {n} (M K : Mat n)
    (hM : M.PosDef) (hK : K.PosSemidef) :
    ∃ (S T : Mat n) (lambda : Vec n), S*T=1 ∧ T*S=1 ∧
      S.transpose*M*S=1 ∧ S.transpose*K*S=Matrix.diagonal lambda ∧
      (∀ i, 0≤lambda i) := by
  have hKs : K.transpose=K := by simpa [Matrix.IsHermitian] using hK.isHermitian
  obtain ⟨S,T,lambda,hST,hTS,hm,hk⟩ := symmetric_simultaneous_diagonalization M K hM hKs
  have hd : (Matrix.diagonal lambda).PosSemidef := by
    rw [← hk]
    simpa using hK.conjTranspose_mul_mul_same S
  exact ⟨S,T,lambda,hST,hTS,hm,hk,Matrix.posSemidef_diagonal_iff.mp hd⟩

end
end PhysHorizon.Oscillations
