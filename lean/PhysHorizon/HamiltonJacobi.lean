module

public import PhysHorizon.Canonical
public import PhysHorizon.Continuum

/-! Hamilton--Jacobi characteristic graphs in a global Cartesian chart.
All first and second derivatives are witnessed. Differentiating the HJ PDE
derives the missing momentum equation; it is not assumed in the lift. -/

@[expose] public section
namespace PhysHorizon.HamiltonJacobi
noncomputable section
open PhysHorizon.Newton PhysHorizon.Canonical Matrix Finset
open PhysHorizon.Continuum (SpaceTime ScalarField)

structure Principal (n : ℕ) where
  scalar : ScalarField n
  secondTime : SpaceTime n → ℝ
  mixed : SpaceTime n → Vec n
  hessian : SpaceTime n → Matrix (Fin n) (Fin n) ℝ
  time_derivative : ∀ z, HasFDerivAt scalar.dt
    (PhysHorizon.Continuum.differential (secondTime z) (mixed z)) z
  space_derivative : ∀ z i, HasFDerivAt (fun y => scalar.grad y i)
    (PhysHorizon.Continuum.differential (mixed z i) (hessian z i)) z
  symmetric : ∀ z, (hessian z).transpose=hessian z

def HJ {n} (H : Observable n) (S : Principal n) : Prop :=
  ∀ z, S.scalar.dt z+H.value (z.2,S.scalar.grad z)=0

theorem momentum_chain {n} (S : Principal n) (q : Motion n) (t : ℝ) (i : Fin n) :
    HasDerivAt (fun s => S.scalar.grad (s,q.position s) i)
      (S.mixed (t,q.position t) i+(S.hessian (t,q.position t)*ᵥq.velocity t) i) t := by
  convert (S.space_derivative (t,q.position t) i).comp_hasDerivAt t
    ((hasDerivAt_id t).prodMk (hasDerivAt_pi.mpr (q.position_derivative t))) using 1
  · rfl
  · simp [PhysHorizon.Continuum.differential,PhysHorizon.Analytical.potentialDifferential,
      dotProductBilin,mulVec,dotProduct]

def lift {n} (S : Principal n) (q : Motion n) : Curve n where
  point t := (q.position t,S.scalar.grad (t,q.position t))
  tangent t := (q.velocity t,S.mixed (t,q.position t)+S.hessian (t,q.position t)*ᵥq.velocity t)
  derivative t := (hasDerivAt_pi.mpr (q.position_derivative t)).prodMk
    (hasDerivAt_pi.mpr (fun i => momentum_chain S q t i))

theorem differentiated_hj {n} (H : Observable n) (S : Principal n) (equation : HJ H S)
    (z : SpaceTime n) (i : Fin n) :
    S.mixed z i+H.dq (z.2,S.scalar.grad z) i+
      ∑ j, H.dp (z.2,S.scalar.grad z) j*S.hessian z j i=0 := by
  classical
  let path : ℝ → SpaceTime n := fun e => (z.1,z.2+e • Pi.single i 1)
  have hp : HasDerivAt path (0,Pi.single i 1) 0 := by
    convert (hasDerivAt_const (0:ℝ) z.1).prodMk
      (hasDerivAt_pi.mpr (fun j : Fin n =>
        ((hasDerivAt_id (0:ℝ)).mul_const ((Pi.single i 1 : Vec n) j)).const_add (z.2 j))) using 1
    · rfl
    · simp
  have h0 : path 0=z := by simp [path]
  have ht := (S.time_derivative (path 0)).comp_hasDerivAt 0 hp
  have hs := hasDerivAt_pi.mpr (fun j => (S.space_derivative (path 0) j).comp_hasDerivAt 0 hp)
  have hx : HasDerivAt (fun e => (path e).2) (Pi.single i 1) 0 := hp.snd
  have hh := ht.add ((H.derivative ((path 0).2,S.scalar.grad (path 0))).comp_hasDerivAt 0 (hx.prodMk hs))
  have he : (fun e => S.scalar.dt (path e)+H.value ((path e).2,S.scalar.grad (path e)))=(fun _ => (0:ℝ)) :=
    funext (fun e => equation (path e))
  change HasDerivAt (fun e => S.scalar.dt (path e)+H.value ((path e).2,S.scalar.grad (path e))) _ 0 at hh
  rw [he] at hh
  have hz := hh.unique (hasDerivAt_const 0 0)
  simpa [h0,PhysHorizon.Continuum.differential,differential_apply,
    PhysHorizon.Analytical.potentialDifferential,dotProductBilin,dotProduct,
    Pi.single_apply,mul_ite,Finset.sum_add_distrib,add_assoc] using hz

theorem characteristic_hamilton {n} (H : Observable n) (S : Principal n) (equation : HJ H S)
    (q : Motion n) (D : Set ℝ)
    (velocity : ∀ t ∈ D, q.velocity t=H.dp (q.position t,S.scalar.grad (t,q.position t))) :
    HamiltonOn H (lift S q) D := by
  intro t ht
  apply Prod.ext (velocity t ht)
  ext i
  have he := differentiated_hj H S equation (t,q.position t) i
  have hs (j : Fin n) : S.hessian (t,q.position t) j i=S.hessian (t,q.position t) i j :=
    congrFun (congrFun (S.symmetric (t,q.position t)) i) j
  simp_rw [hs] at he
  dsimp [lift]
  rw [velocity t ht]
  simp only [mulVec,dotProduct,Pi.add_apply,Pi.neg_apply]
  simp_rw [mul_comm (S.hessian (t,q.position t) i _)]
  linarith

end
end PhysHorizon.HamiltonJacobi
