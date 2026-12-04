module

public import PhysHorizon.PhaseGeometry

/-! General type-II generating functions F(q,P). Nondegeneracy of F_qP
constructs an actual local inverse for (q,P) -> (q,p). The induced canonical
derivative follows from the actual symmetric second derivatives of F, not
from assuming that the proposed transformation is already canonical. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.GeneratingImplicit
noncomputable section
open PhysHorizon.Newton PhysHorizon.Analytical PhysHorizon.Canonical
open Matrix Finset Filter
open scoped Topology

def source {n : ℕ} (F : SecondOrder n) (z : Phase n) : Phase n := (z.1,F.dq z)
def target {n : ℕ} (F : SecondOrder n) (z : Phase n) : Phase n := (F.dp z,z.2)
def sourceDifferential {n : ℕ} (F : SecondOrder n) (z : Phase n) : Phase n →L[ℝ] Phase n :=
  (ContinuousLinearMap.fst ℝ (Vec n) (Vec n)).prod
    (ContinuousLinearMap.pi (fun i => differential (F.qq z i) (F.qp z i)))
def targetDifferential {n : ℕ} (F : SecondOrder n) (z : Phase n) : Phase n →L[ℝ] Phase n :=
  (ContinuousLinearMap.pi (fun i => differential (fun j => F.qp z j i) (F.pp z i))).prod
    (ContinuousLinearMap.snd ℝ (Vec n) (Vec n))

theorem source_derivative {n : ℕ} (F : SecondOrder n) (z : Phase n) :
    HasFDerivAt (source F) (sourceDifferential F z) z :=
  hasFDerivAt_fst.prodMk (hasFDerivAt_pi.mpr (F.q_derivative z))
theorem target_derivative {n : ℕ} (F : SecondOrder n) (z : Phase n) :
    HasFDerivAt (target F) (targetDifferential F z) z :=
  (hasFDerivAt_pi.mpr (F.p_derivative z)).prodMk hasFDerivAt_snd

theorem form_correspondence {n : ℕ} (F : SecondOrder n) (z u v : Phase n) :
    omega (sourceDifferential F z u) (sourceDifferential F z v)=
      omega (targetDifferential F z u) (targetDifferential F z v) := by
  have hqq : (∑ i,∑ j,u.1 i*(F.qq z i j*v.1 j))=
      ∑ i,∑ j,F.qq z i j*u.1 j*v.1 i := by
    rw [Finset.sum_comm]
    apply Finset.sum_congr rfl
    intro i _
    apply Finset.sum_congr rfl
    intro j _
    rw [F.qq_symmetric z j i]; ring
  have hpp : (∑ i,∑ j,F.pp z i j*u.2 j*v.2 i)=
      ∑ i,∑ j,u.2 i*(F.pp z i j*v.2 j) := by
    rw [Finset.sum_comm]
    apply Finset.sum_congr rfl
    intro i _
    apply Finset.sum_congr rfl
    intro j _
    rw [F.pp_symmetric z j i]; ring
  have hqp : (∑ i,∑ j,u.1 i*(F.qp z i j*v.2 j))=
      ∑ i,∑ j,F.qp z j i*u.1 j*v.2 i := by
    rw [Finset.sum_comm]
    apply Finset.sum_congr rfl
    intro i _
    apply Finset.sum_congr rfl
    intro j _
    ring
  have hpq : (∑ i,∑ j,F.qp z i j*u.2 j*v.1 i)=
      ∑ i,∑ j,u.2 i*(F.qp z j i*v.1 j) := by
    rw [Finset.sum_comm]
    apply Finset.sum_congr rfl
    intro i _
    apply Finset.sum_congr rfl
    intro j _
    ring
  simp only [omega,sourceDifferential,targetDifferential,ContinuousLinearMap.prod_apply,
    ContinuousLinearMap.pi_apply,ContinuousLinearMap.coe_fst,ContinuousLinearMap.coe_snd,
    differential_apply,dotProduct,mul_add,add_mul,Finset.sum_add_distrib,
    Finset.mul_sum,Finset.sum_mul]
  change (∑ i,∑ j,u.1 i*(F.qq z i j*v.1 j))+
      (∑ i,∑ j,u.1 i*(F.qp z i j*v.2 j))-
      ((∑ i,∑ j,F.qq z i j*u.1 j*v.1 i)+(∑ i,∑ j,F.qp z i j*u.2 j*v.1 i))=
    (∑ i,∑ j,F.qp z j i*u.1 j*v.2 i)+(∑ i,∑ j,F.pp z i j*u.2 j*v.2 i)-
      ((∑ i,∑ j,u.2 i*(F.qp z j i*v.1 j))+(∑ i,∑ j,u.2 i*(F.pp z i j*v.2 j)))
  rw [hqq,hpp,hqp,hpq]
  ring

theorem mixed_nondegenerate {n : ℕ} (F : SecondOrder n) (z : Phase n)
    (mixed : Function.Injective (fun p : Vec n => (F.qp z)*ᵥp)) :
    Function.Bijective (sourceDifferential F z) := by
  have hi : Function.Injective (sourceDifferential F z) := by
    intro u v he
    change (u.1,fun i => differential (F.qq z i) (F.qp z i) u)=
      (v.1,fun i => differential (F.qq z i) (F.qp z i) v) at he
    obtain ⟨hq,hp⟩ := Prod.mk.inj he
    have hm : (F.qp z)*ᵥu.2=(F.qp z)*ᵥv.2 := by
      ext i
      have hh := congrFun hp i
      simp only [sourceDifferential,ContinuousLinearMap.prod_apply,ContinuousLinearMap.pi_apply,
        differential_apply,hq] at hh
      exact add_left_cancel hh
    exact Prod.ext hq (mixed hm)
  exact ⟨hi,LinearMap.surjective_of_injective hi⟩

theorem canonical_differential {n : ℕ} (F : SecondOrder n) (z : Phase n)
    (A : Phase n ≃L[ℝ] Phase n) (same : (A : Phase n →L[ℝ] Phase n)=sourceDifferential F z) :
    IsSymplectic ((targetDifferential F z).comp (A.symm : Phase n →L[ℝ] Phase n)) := by
  intro u v
  have he := form_correspondence F z (A.symm u) (A.symm v)
  rw [← same] at he
  simpa using he.symm

theorem implicit_canonical_local {n : ℕ} (F : SecondOrder n) (z : Phase n)
    (regular : ContDiffAt ℝ 1 (source F) z)
    (mixed : Function.Injective (fun p : Vec n => (F.qp z)*ᵥp)) :
    ∃ inverse : Phase n → Phase n,
      inverse (source F z)=z ∧
      (∀ᶠ x in 𝓝 z, inverse (source F x)=x) ∧
      (∀ᶠ x in 𝓝 (source F z), source F (inverse x)=x) ∧
      DifferentiableAt ℝ (target F ∘ inverse) (source F z) ∧
      IsSymplectic (fderiv ℝ (target F ∘ inverse) (source F z)) := by
  let A := (LinearEquiv.ofBijective (sourceDifferential F z).toLinearMap
    (mixed_nondegenerate F z mixed)).toContinuousLinearEquiv
  have ha : (A : Phase n →L[ℝ] Phase n)=sourceDifferential F z := rfl
  have hd : HasStrictFDerivAt (source F) (A : Phase n →L[ℝ] Phase n) z := by
    rw [ha,← (source_derivative F z).fderiv]
    exact regular.hasStrictFDerivAt_fderiv (by decide)
  let inverse := hd.localInverse (source F) A z
  have hi : inverse (source F z)=z := hd.localInverse_apply_image
  have ht' : HasFDerivAt (target F ∘ inverse)
      ((targetDifferential F z).comp (A.symm : Phase n →L[ℝ] Phase n)) (source F z) := by
    convert (target_derivative F (inverse (source F z))).comp (source F z)
      hd.to_localInverse.hasFDerivAt using 1
    rw [hi]
  exact ⟨inverse,hi,hd.eventually_left_inverse,hd.eventually_right_inverse,
    ht'.differentiableAt,by rw [ht'.fderiv]; exact canonical_differential F z A ha⟩

end
end PhysHorizon.GeneratingImplicit
