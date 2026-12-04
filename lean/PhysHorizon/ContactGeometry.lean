module

public import PhysHorizon.PhaseGeometry

/-! The standard contact chart T*Q × R. The one-form is differentiated,
its Levi form is proved nondegenerate on the contact planes, and the Reeb
field and strict contact lifts of exact canonical kicks are constructed. -/
set_option autoImplicit false
set_option maxHeartbeats 2000000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.ContactGeometry
noncomputable section
open PhysHorizon.Newton PhysHorizon.Canonical PhysHorizon.Analytical Matrix Finset

abbrev Space (n : ℕ) := Phase n × ℝ
def alpha {n : ℕ} (z u : Space n) := u.2-z.1.2 ⬝ᵥ u.1.1
def levi {n : ℕ} (u v : Space n) := omega u.1 v.1

def alphaDifferential {n : ℕ} (u : Space n) : Space n →L[ℝ] ℝ :=
  -((potentialDifferential u.1.1).comp
    ((ContinuousLinearMap.snd ℝ (Vec n) (Vec n)).comp (ContinuousLinearMap.fst ℝ (Phase n) ℝ)))

theorem alpha_derivative {n : ℕ} (z u : Space n) :
    HasFDerivAt (fun x => alpha x u) (alphaDifferential u) z := by
  have hd := ((potentialDifferential u.1.1).comp
    ((ContinuousLinearMap.snd ℝ (Vec n) (Vec n)).comp
      (ContinuousLinearMap.fst ℝ (Phase n) ℝ))).hasFDerivAt (x := z)
  convert hd.const_sub u.2 using 1
  · funext x
    simp [alpha,ContinuousLinearMap.comp_apply,potentialDifferential,dotProductBilin,dotProduct_comm]
  · apply ContinuousLinearMap.ext
    intro w
    simp [alphaDifferential,ContinuousLinearMap.comp_apply]

theorem exterior_alpha {n : ℕ} (u v : Space n) :
    alphaDifferential v u-alphaDifferential u v=levi u v := by
  simp [alphaDifferential,levi,omega,ContinuousLinearMap.comp_apply,
    potentialDifferential,dotProductBilin,dotProduct_comm]
  ring

/-- A contact plane has a nondegenerate alternating Levi form. This proves
the contact condition rather than recording a label on the one-form. -/
theorem contact_nondegenerate {n : ℕ} (z u : Space n) (horizontal : alpha z u=0)
    (null : ∀ v : Space n, alpha z v=0 → levi u v=0) : u=0 := by
  have hp : u.1=0 := by
    apply omega_nondegenerate
    intro w
    exact null (w,z.1.2 ⬝ᵥ w.1) (by simp [alpha])
  apply Prod.ext hp
  simpa [alpha,hp] using horizontal

def reeb (n : ℕ) : Space n := (0,1)

theorem reeb_conditions {n : ℕ} (z : Space n) :
    alpha z (reeb n)=1 ∧ ∀ v, levi (reeb n) v=0 := by
  simp [alpha,reeb,levi,omega]

theorem reeb_unique {n : ℕ} (z R : Space n) (unit : alpha z R=1)
    (null : ∀ v, levi R v=0) : R=reeb n := by
  have hp : R.1=0 := omega_nondegenerate R.1 (fun w => null (w,0))
  apply Prod.ext hp
  simpa [alpha,hp,reeb] using unit

def liftKick {n : ℕ} (S : Generator n) (z : Space n) : Space n :=
  (generatingKick S z.1,z.2+S.value z.1.1)

def liftKickDifferential {n : ℕ} (S : Generator n) (z : Space n) : Space n →L[ℝ] Space n :=
  ((kickDifferential S z.1.1).comp (ContinuousLinearMap.fst ℝ (Phase n) ℝ)).prod
    ((ContinuousLinearMap.snd ℝ (Phase n) ℝ)+
      (potentialDifferential (S.gradient z.1.1)).comp
        ((ContinuousLinearMap.fst ℝ (Vec n) (Vec n)).comp (ContinuousLinearMap.fst ℝ (Phase n) ℝ)))

theorem lift_kick_derivative {n : ℕ} (S : Generator n) (z : Space n) :
    HasFDerivAt (liftKick S) (liftKickDifferential S z) z := by
  exact ((generating_kick_derivative S z.1).comp z hasFDerivAt_fst).prodMk
    (hasFDerivAt_snd.add ((S.derivative z.1.1).comp z
      (hasFDerivAt_fst.comp z hasFDerivAt_fst)))

theorem strict_contact_lift {n : ℕ} (S : Generator n) (z u : Space n) :
    alpha (liftKick S z) (liftKickDifferential S z u)=alpha z u := by
  simp [alpha,liftKick,liftKickDifferential,generatingKick,kickDifferential,
    potentialDifferential,dotProductBilin,dotProduct,Finset.sum_add_distrib,add_mul]

end
end PhysHorizon.ContactGeometry
