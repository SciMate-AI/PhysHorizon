module

public import PhysHorizon.PhaseGeometry
public import PhysHorizon.MechanicsInstances
public import Mathlib.Analysis.Calculus.MeanValue

/-! A differentiable family of actual Hamilton trajectories. Symplecticity of
the spatial differential is derived from the differentiated Hamilton equation;
it is not a field of the flow object. Mixed derivatives have actual witnesses.
Global existence is a separate obligation, not implicit in an ODE label. -/

set_option autoImplicit false
set_option maxHeartbeats 2000000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.HamiltonFlow
noncomputable section
open PhysHorizon.Newton PhysHorizon.Analytical PhysHorizon.Canonical
open Matrix Finset MeasureTheory

def vectorDifferential {n : ℕ} (H : SecondOrder n) (z : Phase n) :
    Phase n →L[ℝ] Phase n :=
  (ContinuousLinearMap.pi (fun i => differential (fun j => H.qp z j i) (H.pp z i))).prod
    (-(ContinuousLinearMap.pi (fun i => differential (H.qq z i) (H.qp z i))))

theorem vector_derivative {n : ℕ} (H : SecondOrder n) (z : Phase n) :
    HasFDerivAt (hamiltonianVector H.toObservable) (vectorDifferential H z) z :=
  (hasFDerivAt_pi.mpr (H.p_derivative z)).prodMk
    ((hasFDerivAt_pi.mpr (H.q_derivative z)).neg)

theorem infinitesimal_symplectic {n : ℕ} (H : SecondOrder n) (z u v : Phase n) :
    omega (vectorDifferential H z u) v+omega u (vectorDifferential H z v)=0 := by
  simp only [omega,vectorDifferential,ContinuousLinearMap.prod_apply,
    ContinuousLinearMap.pi_apply,neg_apply,Pi.neg_apply,
    differential_apply,dotProduct,neg_mul,mul_neg,Finset.sum_neg_distrib,sub_neg_eq_add]
  simp only [add_mul,mul_add,Finset.sum_add_distrib,Finset.sum_mul,Finset.mul_sum]
  have hqq : (∑ i, ∑ j, H.qq z i j*u.1 j*v.1 i)=
      ∑ i, ∑ j, u.1 i*(H.qq z i j*v.1 j) := by
    rw [Finset.sum_comm]
    apply Finset.sum_congr rfl
    intro i _
    apply Finset.sum_congr rfl
    intro j _
    rw [H.qq_symmetric z j i]
    ring
  have hpp : (∑ i, ∑ j, H.pp z i j*u.2 j*v.2 i)=
      ∑ i, ∑ j, u.2 i*(H.pp z i j*v.2 j) := by
    rw [Finset.sum_comm]
    apply Finset.sum_congr rfl
    intro i _
    apply Finset.sum_congr rfl
    intro j _
    rw [H.pp_symmetric z j i]
    ring
  have hqp : (∑ i, ∑ j, H.qp z j i*u.1 j*v.2 i)=
      ∑ i, ∑ j, u.1 i*(H.qp z i j*v.2 j) := by
    rw [Finset.sum_comm]
    apply Finset.sum_congr rfl
    intro i _
    apply Finset.sum_congr rfl
    intro j _
    ring
  have hpq : (∑ i, ∑ j, H.qp z i j*u.2 j*v.1 i)=
      ∑ i, ∑ j, u.2 i*(H.qp z j i*v.1 j) := by
    rw [Finset.sum_comm]
    apply Finset.sum_congr rfl
    intro i _
    apply Finset.sum_congr rfl
    intro j _
    ring
  rw [hqq,hpp,hqp,hpq]
  ring

structure Jet (n : ℕ) where
  point : ℝ → Phase n → Phase n
  rate : ℝ → Phase n → Phase n
  spatial : ℝ → Phase n → Phase n →L[ℝ] Phase n
  mixed : ℝ → Phase n → Phase n →L[ℝ] Phase n
  time_derivative : ∀ t z, HasDerivAt (fun s => point s z) (rate t z) t
  space_derivative : ∀ t z, HasFDerivAt (point t) (spatial t z) z
  rate_derivative : ∀ t z, HasFDerivAt (rate t) (mixed t z) z
  spatial_time : ∀ t z u, HasDerivAt (fun s => spatial s z u) (mixed t z u) t

def Solves {n : ℕ} (H : Observable n) (F : Jet n) : Prop :=
  ∀ t z, F.rate t z=hamiltonianVector H (F.point t z)

theorem variational_equation {n : ℕ} (H : SecondOrder n) (F : Jet n)
    (law : Solves H.toObservable F) (t : ℝ) (z u : Phase n) :
    F.mixed t z u=vectorDifferential H (F.point t z) (F.spatial t z u) := by
  have hd := (vector_derivative H (F.point t z)).comp z (F.space_derivative t z)
  have he : F.rate t=(hamiltonianVector H.toObservable) ∘ F.point t := funext (law t)
  have hm := F.rate_derivative t z
  rw [he] at hm
  exact congrArg (fun A : Phase n →L[ℝ] Phase n => A u) (hm.unique hd)

theorem pairing_derivative {n : ℕ} (H : SecondOrder n) (F : Jet n)
    (law : Solves H.toObservable F) (t : ℝ) (z u v : Phase n) :
    HasDerivAt (fun s => omega (F.spatial s z u) (F.spatial s z v)) 0 t := by
  have hq (w : Phase n) (i : Fin n) :=
    (ContinuousLinearMap.proj i : Vec n →L[ℝ] ℝ).hasFDerivAt.comp_hasDerivAt t
      (F.spatial_time t z w).fst
  have hp (w : Phase n) (i : Fin n) :=
    (ContinuousLinearMap.proj i : Vec n →L[ℝ] ℝ).hasFDerivAt.comp_hasDerivAt t
      (F.spatial_time t z w).snd
  have hd := (HasDerivAt.sum (u := Finset.univ) (fun i _ => (hq u i).mul (hp v i))).sub
    (HasDerivAt.sum (u := Finset.univ) (fun i _ => (hp u i).mul (hq v i)))
  convert hd using 1
  · funext s
    simp [omega,dotProduct,Finset.sum_apply]
  · have he := infinitesimal_symplectic H (F.point t z) (F.spatial t z u) (F.spatial t z v)
    rw [← variational_equation H F law,← variational_equation H F law] at he
    simp only [omega,dotProduct] at he
    simp only [Function.comp_apply,ContinuousLinearMap.proj_apply,Finset.sum_add_distrib]
    linarith

theorem differential_symplectic {n : ℕ} (H : SecondOrder n) (F : Jet n)
    (law : Solves H.toObservable F) (initial : ∀ z, F.point 0 z=z)
    (t : ℝ) (z : Phase n) : IsSymplectic (F.spatial t z) := by
  have hzero : F.spatial 0 z=ContinuousLinearMap.id ℝ (Phase n) := by
    have he : F.point 0=id := funext initial
    have hd := F.space_derivative 0 z
    rw [he] at hd
    exact hd.unique (hasFDerivAt_id z)
  intro u v
  have hc := is_const_of_deriv_eq_zero
    (fun s => (pairing_derivative H F law s z u v).differentiableAt)
    (fun s => (pairing_derivative H F law s z u v).deriv) t 0
  simpa only [hzero,ContinuousLinearMap.id_apply] using hc

theorem flow_canonical {n : ℕ} (H : SecondOrder n) (F : Jet n)
    (law : Solves H.toObservable F) (initial : ∀ z, F.point 0 z=z) (t : ℝ) :
    IsCanonical (F.point t) := by
  intro z
  refine ⟨(F.space_derivative t z).differentiableAt,?_⟩
  rw [(F.space_derivative t z).fderiv]
  exact differential_symplectic H F law initial t z

theorem flow_volume {n : ℕ} (H : SecondOrder n) (F : Jet n)
    (law : Solves H.toObservable F) (initial : ∀ z, F.point 0 z=z)
    (t : ℝ) (D : Set (Phase n)) (measurable : MeasurableSet D)
    (injective : Set.InjOn (F.point t) D) :
    ((volume : Measure (Vec n)).prod volume) (F.point t '' D)=
      ((volume : Measure (Vec n)).prod volume) D :=
  PhysHorizon.PhaseGeometry.canonical_volume _ (flow_canonical H F law initial t)
    D measurable injective

theorem group_injective {n : ℕ} (F : Jet n) (initial : ∀ z, F.point 0 z=z)
    (group : ∀ s t z, F.point s (F.point t z)=F.point (s+t) z) (t : ℝ) :
    Function.Injective (F.point t) := by
  intro x y he
  have hh := congrArg (F.point (-t)) he
  simpa only [group,neg_add_cancel,initial] using hh

/-- An actual global flow; the nonzero momentum is retained as initial data. -/
def freeHamiltonian (m : ℝ) : SecondOrder 1 where
  toObservable := PhysHorizon.MechanicsInstances.freeHamiltonian m
  qq _ := 0
  qp _ := 0
  pp _ := fun _ _ => 1/m
  q_derivative z i := by
    convert hasFDerivAt_const (c := (0:ℝ)) (x := z) using 1
    · rfl
    · apply ContinuousLinearMap.ext
      intro u
      simp [differential_apply]
  p_derivative z i := by
    have hp := (ContinuousLinearMap.proj (0:Fin 1) : Vec 1 →L[ℝ] ℝ).hasFDerivAt.comp z hasFDerivAt_snd
    convert hp.mul_const (1/m) using 1
    · funext y
      simp [PhysHorizon.MechanicsInstances.freeHamiltonian]
      ring
    · apply ContinuousLinearMap.ext
      intro u
      simp [differential_apply]
  qq_symmetric _ _ _ := rfl
  pp_symmetric _ _ _ := rfl

def freeSpatial (m t : ℝ) : Phase 1 →L[ℝ] Phase 1 :=
  ((ContinuousLinearMap.fst ℝ (Vec 1) (Vec 1))+
    (t/m) • (ContinuousLinearMap.snd ℝ (Vec 1) (Vec 1))).prod
      (ContinuousLinearMap.snd ℝ (Vec 1) (Vec 1))

def freeMixed (m : ℝ) : Phase 1 →L[ℝ] Phase 1 :=
  ((1/m) • (ContinuousLinearMap.snd ℝ (Vec 1) (Vec 1))).prod 0

def freeFlow (m : ℝ) : Jet 1 where
  point t z := (z.1+(t/m) • z.2,z.2)
  rate _ z := ((1/m) • z.2,0)
  spatial t _ := freeSpatial m t
  mixed _ _ := freeMixed m
  time_derivative t z := by
    convert (((hasDerivAt_id t).div_const m).smul_const z.2).const_add z.1 |>.prodMk
      (hasDerivAt_const t z.2) using 1 <;> simp
  space_derivative t z := (freeSpatial m t).hasFDerivAt
  rate_derivative _ z := (freeMixed m).hasFDerivAt
  spatial_time t _ u := by
    convert (((hasDerivAt_id t).div_const m).smul_const u.2).const_add u.1 |>.prodMk
      (hasDerivAt_const t u.2) using 1 <;> simp [freeSpatial,freeMixed]

theorem free_flow_solves (m : ℝ) : Solves (freeHamiltonian m).toObservable (freeFlow m) := by
  intro t z
  apply Prod.ext
  · ext i
    fin_cases i
    simp [freeFlow,freeHamiltonian,hamiltonianVector,PhysHorizon.MechanicsInstances.freeHamiltonian]
    ring
  · simp [freeFlow,freeHamiltonian,hamiltonianVector,PhysHorizon.MechanicsInstances.freeHamiltonian]

theorem free_flow_initial (m : ℝ) : ∀ z, (freeFlow m).point 0 z=z := by
  intro z
  simp [freeFlow]

theorem free_flow_group (m s t : ℝ) (z : Phase 1) :
    (freeFlow m).point s ((freeFlow m).point t z)=(freeFlow m).point (s+t) z := by
  apply Prod.ext
  · ext i
    simp [freeFlow,smul_eq_mul,add_div]
    ring
  · rfl

theorem free_flow_volume (m t : ℝ) (D : Set (Phase 1)) (measurable : MeasurableSet D) :
    ((volume : Measure (Vec 1)).prod volume) ((freeFlow m).point t '' D)=
      ((volume : Measure (Vec 1)).prod volume) D :=
  flow_volume (freeHamiltonian m) (freeFlow m) (free_flow_solves m) (free_flow_initial m)
    t D measurable (group_injective (freeFlow m) (free_flow_initial m) (free_flow_group m) t).injOn

end
end PhysHorizon.HamiltonFlow
