module

public import PhysHorizon.HamiltonJacobi
public import PhysHorizon.ActionAngle
public import PhysHorizon.MechanicsInstances

/-! Complete Hamilton--Jacobi integrals. Parameters, their derivatives and
the nondegenerate mixed differential are explicit. Constancy of beta
determines characteristics, rather than assuming their solved velocities. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.HJComplete
noncomputable section
open PhysHorizon.Newton PhysHorizon.Canonical PhysHorizon.HamiltonJacobi
open PhysHorizon.Continuum PhysHorizon.Analytical Matrix Finset

structure Family (n : ℕ) where
  principal : Vec n → Principal n
  beta : Vec n → VectorField n
  parameter_derivative : ∀ a z, HasFDerivAt (fun b => (principal b).scalar.value z)
    (potentialDifferential (fun j => (beta a j).value z)) a
  time_parameter : ∀ a z, HasFDerivAt (fun b => (principal b).scalar.dt z)
    (potentialDifferential (fun j => (beta a j).dt z)) a
  space_parameter : ∀ a z i, HasFDerivAt (fun b => (principal b).scalar.grad z i)
    (potentialDifferential (fun j => (beta a j).grad z i)) a

def mixed {n : ℕ} (S : Family n) (a : Vec n) (z : SpaceTime n) : Matrix (Fin n) (Fin n) ℝ :=
  fun j i => (S.beta a j).grad z i

theorem parameter_hj {n : ℕ} (H : Observable n) (S : Family n)
    (equation : ∀ a, HJ H (S.principal a)) (a : Vec n) (z : SpaceTime n) (j : Fin n) :
    (S.beta a j).dt z+∑ i, H.dp (z.2,(S.principal a).scalar.grad z) i*(S.beta a j).grad z i=0 := by
  have hp := hasFDerivAt_pi.mpr (S.space_parameter a z)
  have ht := (S.time_parameter a z).add ((H.derivative (z.2,(S.principal a).scalar.grad z)).comp a
    ((hasFDerivAt_const z.2 a).prodMk hp))
  have he : (fun b => (S.principal b).scalar.dt z+H.value (z.2,(S.principal b).scalar.grad z))=
      (fun _ : Vec n => (0:ℝ)) := funext (fun b => equation b z)
  change HasFDerivAt (fun b => (S.principal b).scalar.dt z+H.value (z.2,(S.principal b).scalar.grad z)) _ a at ht
  rw [he] at ht
  have hz := congrArg (fun L : Vec n →L[ℝ] ℝ => L (Pi.single j 1))
    (ht.unique (hasFDerivAt_const (0:ℝ) a))
  simpa [Canonical.differential_apply,potentialDifferential,dotProductBilin,dotProduct,
    Pi.single_apply,ite_mul,mul_ite,Finset.sum_ite_eq',ContinuousLinearMap.comp_apply] using hz

theorem beta_derivative {n : ℕ} (H : Observable n) (S : Family n)
    (equation : ∀ a, HJ H (S.principal a)) (a : Vec n) (q : Motion n) (t : ℝ)
    (velocity : q.velocity t=H.dp (q.position t,(S.principal a).scalar.grad (t,q.position t)))
    (j : Fin n) : HasDerivAt (fun s => (S.beta a j).value (s,q.position s)) 0 t := by
  have hd := (S.beta a j).derivative (t,q.position t) |>.comp_hasDerivAt t
    ((hasDerivAt_id t).prodMk (hasDerivAt_pi.mpr (q.position_derivative t)))
  convert hd using 1
  · rfl
  · have hh := parameter_hj H S equation a (t,q.position t) j
    simp [Continuum.differential,potentialDifferential,dotProductBilin,dotProduct,velocity]
    simpa [mul_comm] using hh.symm

theorem beta_constant {n : ℕ} (H : Observable n) (S : Family n)
    (equation : ∀ a, HJ H (S.principal a)) (a : Vec n) (q : Motion n) (lo hi : ℝ)
    (velocity : ∀ t∈Set.Icc lo hi,
      q.velocity t=H.dp (q.position t,(S.principal a).scalar.grad (t,q.position t))) :
    ∀ t∈Set.Icc lo hi, ∀ j, (S.beta a j).value (t,q.position t)=(S.beta a j).value (lo,q.position lo) := by
  intro t ht j
  exact constant_of_has_deriv_right_zero
    (fun s hs => (beta_derivative H S equation a q s (velocity s hs) j).continuousAt.continuousWithinAt)
    (fun s hs => (beta_derivative H S equation a q s (velocity s ⟨hs.1,hs.2.le⟩) j).hasDerivWithinAt) t ht

theorem reconstruct_velocity {n : ℕ} (H : Observable n) (S : Family n)
    (equation : ∀ a, HJ H (S.principal a)) (a : Vec n) (q : Motion n) (t : ℝ)
    (nondegenerate : Function.Injective (fun v => mixed S a (t,q.position t)*ᵥv))
    (constants : ∀ j, HasDerivAt (fun s => (S.beta a j).value (s,q.position s)) 0 t) :
    q.velocity t=H.dp (q.position t,(S.principal a).scalar.grad (t,q.position t)) := by
  apply nondegenerate
  ext j
  have hd := (S.beta a j).derivative (t,q.position t) |>.comp_hasDerivAt t
    ((hasDerivAt_id t).prodMk (hasDerivAt_pi.mpr (q.position_derivative t)))
  have hz := hd.unique (constants j)
  have hh := parameter_hj H S equation a (t,q.position t) j
  simp [Continuum.differential,potentialDifferential,dotProductBilin,dotProduct] at hz
  simp [mixed,mulVec,dotProduct]
  simpa [mul_comm] using (show (∑ i, (S.beta a j).grad (t,q.position t) i*q.velocity t i)=
    (∑ i, H.dp (q.position t,(S.principal a).scalar.grad (t,q.position t)) i*
      (S.beta a j).grad (t,q.position t) i) by linarith)

theorem complete_integral_hamilton {n : ℕ} (H : Observable n) (S : Family n)
    (equation : ∀ a, HJ H (S.principal a)) (a : Vec n) (q : Motion n) (D : Set ℝ)
    (nondegenerate : ∀ t∈D, Function.Injective (fun v => mixed S a (t,q.position t)*ᵥv))
    (constants : ∀ t∈D, ∀ j, HasDerivAt (fun s => (S.beta a j).value (s,q.position s)) 0 t) :
    HamiltonOn H (lift (S.principal a) q) D := by
  apply characteristic_hamilton H (S.principal a) (equation a) q D
  intro t ht
  exact reconstruct_velocity H S equation a q t (nondegenerate t ht) (constants t ht)

/-- A nonempty complete family: S=a q-a²t/(2m), beta=q-a t/m.
The parameter derivatives are constructed; no solved velocity is an input. -/
def freeFamily (m : ℝ) : Family 1 where
  principal a := MechanicsInstances.freePrincipal m (a 0)
  beta a _ := MechanicsInstances.affineField 0 (-(a 0)/m) ![1]
  parameter_derivative a z := by
    have hd := (ContinuousLinearMap.proj (0:Fin 1) : Vec 1 →L[ℝ] ℝ).hasFDerivAt (x := a)
    convert (hd.mul_const (z.2 0)).sub ((hd.pow 2).mul_const (1/(2*m)) |>.mul_const z.1) using 1
    · funext b
      simp [MechanicsInstances.freePrincipal,div_eq_mul_inv]
    · apply ContinuousLinearMap.ext
      intro u
      simp [MechanicsInstances.affineField,potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
      ring
  time_parameter a _ := by
    have hd := (ContinuousLinearMap.proj (0:Fin 1) : Vec 1 →L[ℝ] ℝ).hasFDerivAt (x := a)
    convert (hd.pow 2).neg.mul_const (1/(2*m)) using 1
    · funext b
      simp [MechanicsInstances.freePrincipal,div_eq_mul_inv]
    · apply ContinuousLinearMap.ext
      intro u
      simp [MechanicsInstances.affineField,potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]
      ring
  space_parameter a _ i := by
    convert (ContinuousLinearMap.proj (0:Fin 1) : Vec 1 →L[ℝ] ℝ).hasFDerivAt (x := a) using 1
    · rfl
    · apply ContinuousLinearMap.ext
      intro u
      fin_cases i
      simp [MechanicsInstances.affineField,potentialDifferential,dotProductBilin,dotProduct,Fin.sum_univ_succ]

theorem free_family_hj (m : ℝ) : ∀ a, HJ (MechanicsInstances.freeHamiltonian m) ((freeFamily m).principal a) :=
  fun a => MechanicsInstances.free_hj m (a 0)

theorem free_family_regular (m : ℝ) (a : Vec 1) (z : SpaceTime 1) :
    Function.Injective (fun v => mixed (freeFamily m) a z*ᵥv) := by
  intro u v he
  ext i
  fin_cases i
  simpa [mixed,freeFamily,MechanicsInstances.affineField,mulVec,dotProduct] using congrFun he 0

end
end PhysHorizon.HJComplete
