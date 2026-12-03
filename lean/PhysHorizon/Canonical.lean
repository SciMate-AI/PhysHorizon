module

public import PhysHorizon.Analytical

/-! Canonical phase space, differentiable Hamiltonians and observables,
Poisson evolution and linear symplectic maps. These are finite-dimensional
global canonical charts, not a claim to a general symplectic atlas. -/

@[expose] public section
namespace PhysHorizon.Canonical
noncomputable section
open PhysHorizon.Newton PhysHorizon.Analytical Matrix Finset

abbrev Phase (n : ℕ) := Vec n × Vec n

def differential {n} (dq dp : Vec n) : Phase n →L[ℝ] ℝ :=
  (potentialDifferential dq).comp (ContinuousLinearMap.fst ℝ (Vec n) (Vec n))+
  (potentialDifferential dp).comp (ContinuousLinearMap.snd ℝ (Vec n) (Vec n))

theorem differential_apply {n} (dq dp : Vec n) (v : Phase n) :
    differential dq dp v=(∑ i, dq i*v.1 i)+(∑ i, dp i*v.2 i) := by
  simp [differential,potentialDifferential,dotProductBilin,dotProduct]

structure Observable (n : ℕ) where
  value : Phase n → ℝ
  dq : Phase n → Vec n
  dp : Phase n → Vec n
  derivative : ∀ z, HasFDerivAt value (differential (dq z) (dp z)) z

def positionObservable {n} (i : Fin n) : Observable n where
  value z := z.1 i
  dq _ := Pi.single i 1
  dp _ := 0
  derivative z := by
    have hd := (ContinuousLinearMap.proj i : Vec n →L[ℝ] ℝ).hasFDerivAt.comp z hasFDerivAt_fst
    convert hd using 1
    · rfl
    · apply ContinuousLinearMap.ext
      intro v
      simp [differential_apply,Pi.single_apply,ite_mul]

def momentumObservable {n} (i : Fin n) : Observable n where
  value z := z.2 i
  dq _ := 0
  dp _ := Pi.single i 1
  derivative z := by
    have hd := (ContinuousLinearMap.proj i : Vec n →L[ℝ] ℝ).hasFDerivAt.comp z hasFDerivAt_snd
    convert hd using 1
    · rfl
    · apply ContinuousLinearMap.ext
      intro v
      simp [differential_apply,Pi.single_apply,ite_mul]

def Observable.mul {n} (F G : Observable n) : Observable n where
  value z := F.value z*G.value z
  dq z i := F.value z*G.dq z i+G.value z*F.dq z i
  dp z i := F.value z*G.dp z i+G.value z*F.dp z i
  derivative z := by
    convert (F.derivative z).mul (G.derivative z) using 1
    apply ContinuousLinearMap.ext
    intro v
    simp only [differential_apply,add_apply,smul_apply,smul_eq_mul]
    simp_rw [add_mul,Finset.sum_add_distrib,mul_assoc,← Finset.mul_sum]
    ring

def bracket {n} (F G : Observable n) (z : Phase n) :=
  ∑ i, (F.dq z i*G.dp z i-F.dp z i*G.dq z i)

theorem canonical_position_momentum {n} (i j : Fin n) (z : Phase n) :
    bracket (positionObservable i) (momentumObservable j) z=if i=j then 1 else 0 := by
  simp [bracket,positionObservable,momentumObservable,Pi.single_apply,eq_comm]

theorem canonical_same_brackets {n} (i j : Fin n) (z : Phase n) :
    bracket (positionObservable i) (positionObservable j) z=0 ∧
      bracket (momentumObservable i) (momentumObservable j) z=0 := by
  simp [bracket,positionObservable,momentumObservable]

theorem bracket_antisymmetric {n} (F G : Observable n) (z : Phase n) :
    bracket F G z= -bracket G F z := by
  simp only [bracket,← Finset.sum_neg_distrib]
  apply Finset.sum_congr rfl
  intro i _
  ring

theorem bracket_self {n} (F : Observable n) (z : Phase n) : bracket F F z=0 := by
  simp [bracket,mul_comm]

theorem bracket_leibniz {n} (F G H : Observable n) (z : Phase n) :
    bracket (F.mul G) H z=F.value z*bracket G H z+G.value z*bracket F H z := by
  simp only [bracket,Observable.mul,Finset.mul_sum,← Finset.sum_add_distrib]
  apply Finset.sum_congr rfl
  intro i _
  ring

structure Curve (n : ℕ) where
  point : ℝ → Phase n
  tangent : ℝ → Phase n
  derivative : ∀ t, HasDerivAt point (tangent t) t

def HamiltonOn {n} (H : Observable n) (c : Curve n) (D : Set ℝ) : Prop :=
  ∀ t ∈ D, c.tangent t=(H.dp (c.point t),-H.dq (c.point t))

theorem poisson_evolution {n} (F H : Observable n) (c : Curve n) (D : Set ℝ)
    (law : HamiltonOn H c D) (t : ℝ) (ht : t ∈ D) :
    HasDerivAt (fun s => F.value (c.point s)) (bracket F H (c.point t)) t := by
  convert (F.derivative (c.point t)).comp_hasDerivAt t (c.derivative t) using 1
  · rfl
  · rw [law t ht,differential_apply]
    simp [bracket,mul_neg,sub_eq_add_neg,Finset.sum_add_distrib,Finset.sum_neg_distrib]

theorem first_integral {n} (F H : Observable n) (c : Curve n) (a b : ℝ)
    (law : HamiltonOn H c (Set.Icc a b))
    (commutes : ∀ t ∈ Set.Icc a b, bracket F H (c.point t)=0) :
    ∀ t ∈ Set.Icc a b, F.value (c.point t)=F.value (c.point a) := by
  apply constant_of_has_deriv_right_zero
  · intro t ht
    exact (poisson_evolution F H c _ law t ht).continuousAt.continuousWithinAt
  · intro t ht
    have hm : t ∈ Set.Icc a b := ⟨ht.1,ht.2.le⟩
    simpa [commutes t hm] using (poisson_evolution F H c _ law t hm).hasDerivWithinAt (s := Set.Ici t)

theorem hamiltonian_conservation {n} (H : Observable n) (c : Curve n) (a b : ℝ)
    (law : HamiltonOn H c (Set.Icc a b)) :
    ∀ t ∈ Set.Icc a b, H.value (c.point t)=H.value (c.point a) :=
  first_integral H H c a b law (fun t _ => bracket_self H (c.point t))

def omega {n} (u v : Phase n) := u.1 ⬝ᵥ v.2-u.2 ⬝ᵥ v.1

theorem omega_antisymmetric {n} (u v : Phase n) : omega u v= -omega v u := by
  simp only [omega,dotProduct_comm]
  ring

theorem omega_nondegenerate {n} (u : Phase n) (h : ∀ v, omega u v=0) : u=0 := by
  classical
  apply Prod.ext <;> ext i
  · have hi := h (0,Pi.single i 1)
    simpa [omega,dotProduct,Pi.single_apply,mul_ite] using hi
  · have hi := h (Pi.single i 1,0)
    simpa [omega,dotProduct,Pi.single_apply,mul_ite] using hi

def hamiltonianVector {n} (H : Observable n) (z : Phase n) : Phase n := (H.dp z,-H.dq z)

theorem hamiltonian_symplectic {n} (H : Observable n) (z v : Phase n) :
    omega (hamiltonianVector H z) v=differential (H.dq z) (H.dp z) v := by
  rw [omega,differential_apply]
  simp [hamiltonianVector,dotProduct,Finset.sum_neg_distrib]
  ring

def IsSymplectic {n} (f : Phase n → Phase n) : Prop := ∀ u v, omega (f u) (f v)=omega u v

theorem symplectic_injective {n} (f : Phase n →ₗ[ℝ] Phase n)
    (h : IsSymplectic f) : Function.Injective f := by
  intro u v he
  have hz : u-v=0 := by
    apply omega_nondegenerate
    intro w
    have hh := h (u-v) w
    rw [map_sub,he,sub_self] at hh
    simpa [omega] using hh.symm
  exact sub_eq_zero.mp hz

theorem symplectic_composition {n} (f g : Phase n → Phase n)
    (hf : IsSymplectic f) (hg : IsSymplectic g) : IsSymplectic (g ∘ f) := by
  intro u v
  exact (hg (f u) (f v)).trans (hf u v)

def shear {n} (S : Matrix (Fin n) (Fin n) ℝ) (z : Phase n) : Phase n := (z.1+S*ᵥz.2,z.2)
def unshear {n} (S : Matrix (Fin n) (Fin n) ℝ) (z : Phase n) : Phase n := (z.1-S*ᵥz.2,z.2)

theorem shear_inverse {n} (S : Matrix (Fin n) (Fin n) ℝ) (z : Phase n) :
    unshear S (shear S z)=z ∧ shear S (unshear S z)=z := by
  constructor <;> apply Prod.ext <;> simp [shear,unshear]

theorem symmetric_shear {n} (S : Matrix (Fin n) (Fin n) ℝ) (hS : S.transpose=S) :
    IsSymplectic (shear S) := by
  intro u v
  have hs : (S*ᵥu.2) ⬝ᵥ v.2=u.2 ⬝ᵥ (S*ᵥv.2) := by
    calc
      (S*ᵥu.2) ⬝ᵥ v.2=((S.transpose)*ᵥu.2) ⬝ᵥ v.2 := by rw [hS]
      _ = u.2 ⬝ᵥ (S*ᵥv.2) := by rw [mulVec_transpose,dotProduct_mulVec]
  simp only [shear,omega,add_dotProduct,dotProduct_add]
  rw [hs]
  ring

/-- Second derivatives are derivatives of the actual first derivatives.
Mixed partial symmetry is encoded once by qp; the qq and pp symmetries are
explicit obligations, not assumptions of the Jacobi identity. -/
structure SecondOrder (n : ℕ) extends Observable n where
  qq : Phase n → Fin n → Fin n → ℝ
  qp : Phase n → Fin n → Fin n → ℝ
  pp : Phase n → Fin n → Fin n → ℝ
  q_derivative : ∀ z i, HasFDerivAt (fun y => dq y i) (differential (qq z i) (qp z i)) z
  p_derivative : ∀ z i, HasFDerivAt (fun y => dp y i)
    (differential (fun j => qp z j i) (pp z i)) z
  qq_symmetric : ∀ z i j, qq z j i=qq z i j
  pp_symmetric : ∀ z i j, pp z j i=pp z i j

set_option backward.isDefEq.respectTransparency false in
def SecondOrder.poisson {n} (F G : SecondOrder n) : Observable n where
  value := bracket F.toObservable G.toObservable
  dq z i := ∑ j, (F.qq z j i*G.dp z j+F.dq z j*G.qp z i j-
    F.qp z i j*G.dq z j-F.dp z j*G.qq z j i)
  dp z i := ∑ j, (F.qp z j i*G.dp z j+F.dq z j*G.pp z j i-
    F.pp z j i*G.dq z j-F.dp z j*G.qp z j i)
  derivative z := by
    have h := HasFDerivAt.sum (u := Finset.univ) (fun j _ =>
      ((F.q_derivative z j).mul (G.p_derivative z j)).sub
        ((F.p_derivative z j).mul (G.q_derivative z j)))
    convert h using 1
    · funext y
      simp [bracket,Finset.sum_apply]
    · apply ContinuousLinearMap.ext
      intro v
      simp only [differential_apply,ContinuousLinearMap.sum_apply,add_apply,sub_apply,
        smul_apply,smul_eq_mul,Finset.sum_add_distrib,Finset.sum_sub_distrib]
      simp only [add_mul,sub_mul,mul_add,mul_sub,Finset.sum_mul,Finset.mul_sum,
        Finset.sum_add_distrib,Finset.sum_sub_distrib,mul_assoc]
      simp only [← Finset.sum_add_distrib,← Finset.sum_sub_distrib]
      rw [Finset.sum_comm]
      apply Finset.sum_congr rfl
      intro i hi
      apply Finset.sum_congr rfl
      intro j hj
      ring

set_option backward.isDefEq.respectTransparency false in
theorem poisson_jacobi {n} (F G H : SecondOrder n) (z : Phase n) :
    bracket F.toObservable (G.poisson H) z+
      bracket G.toObservable (H.poisson F) z+
      bracket H.toObservable (F.poisson G) z=0 := by
  let term (A B C : SecondOrder n) (i j : Fin n) : ℝ :=
    A.dq z i*(B.qp z j i*C.dp z j+B.dq z j*C.pp z j i-
      B.pp z j i*C.dq z j-B.dp z j*C.qp z j i)-
    A.dp z i*(B.qq z j i*C.dp z j+B.dq z j*C.qp z i j-
      B.qp z i j*C.dq z j-B.dp z j*C.qq z j i)
  let T (i j : Fin n) := term F G H i j+term G H F i j+term H F G i j
  have expansion (A B C : SecondOrder n) :
      bracket A.toObservable (B.poisson C) z=∑ i, ∑ j, term A B C i j := by
    simp only [bracket,SecondOrder.poisson,term]
    simp only [mul_add,mul_sub,Finset.mul_sum,
      Finset.sum_sub_distrib,Finset.sum_add_distrib]
  rw [expansion,expansion,expansion]
  change (∑ i, ∑ j, term F G H i j)+(∑ i, ∑ j, term G H F i j)+
    (∑ i, ∑ j, term H F G i j)=0
  simp only [← Finset.sum_add_distrib]
  change (∑ i, ∑ j, T i j)=0
  have antisymm (i j : Fin n) : T i j+T j i=0 := by
    dsimp [T,term]
    rw [F.qq_symmetric z j i,F.pp_symmetric z j i,
      G.qq_symmetric z j i,G.pp_symmetric z j i,
      H.qq_symmetric z j i,H.pp_symmetric z j i]
    ring
  have hzero : (∑ i, ∑ j, T i j)+(∑ i, ∑ j, T j i)=0 := by
    simp only [← Finset.sum_add_distrib,antisymm,Finset.sum_const_zero]
  have hswap : (∑ i, ∑ j, T j i)=(∑ i, ∑ j, T i j) := Finset.sum_comm
  rw [hswap] at hzero
  linarith

theorem hamiltonian_divergence {n} (H : SecondOrder n) (z : Phase n) :
    (∑ i, fderiv ℝ (fun x => H.dp (x,z.2) i) z.1 (Pi.single i 1))+
      (∑ i, fderiv ℝ (fun p => -H.dq (z.1,p) i) z.2 (Pi.single i 1))=0 := by
  have dq (i : Fin n) : fderiv ℝ (fun p => -H.dq (z.1,p) i) z.2=
      -((differential (H.qq z i) (H.qp z i)).comp
        (ContinuousLinearMap.inr ℝ (Vec n) (Vec n))) := by
    have hc : HasFDerivAt (fun p : Vec n => (z.1,p))
        (ContinuousLinearMap.inr ℝ (Vec n) (Vec n)) z.2 :=
      (hasFDerivAt_const z.1 (x := z.2)).prodMk (hasFDerivAt_id z.2)
    exact (((H.q_derivative z i).comp z.2 hc).neg).fderiv
  have dp (i : Fin n) : fderiv ℝ (fun x => H.dp (x,z.2) i) z.1=
      (differential (fun j => H.qp z j i) (H.pp z i)).comp
        (ContinuousLinearMap.inl ℝ (Vec n) (Vec n)) := by
    have hc : HasFDerivAt (fun x : Vec n => (x,z.2))
        (ContinuousLinearMap.inl ℝ (Vec n) (Vec n)) z.1 :=
      (hasFDerivAt_id z.1).prodMk (hasFDerivAt_const z.2 (x := z.1))
    exact ((H.p_derivative z i).comp z.1 hc).fderiv
  simp_rw [dq,dp]
  simp [differential_apply,ContinuousLinearMap.comp_apply,Pi.single_apply,mul_ite]

/-- A nonlinear canonical map preserves the symplectic form on actual
tangent vectors at each point. It is distinct from IsSymplectic, which is
the existing value-level interface for linear maps. -/
def IsCanonical {n} (f : Phase n → Phase n) : Prop :=
  ∀ z, DifferentiableAt ℝ f z ∧ ∀ u v,
    omega (fderiv ℝ f z u) (fderiv ℝ f z v)=omega u v

theorem canonical_composition {n} (f g : Phase n → Phase n)
    (hf : IsCanonical f) (hg : IsCanonical g) : IsCanonical (g ∘ f) := by
  intro z
  refine ⟨(hg (f z)).1.comp z (hf z).1,?_⟩
  intro u v
  rw [fderiv_comp z (hg (f z)).1 (hf z).1]
  exact ((hg (f z)).2 _ _).trans ((hf z).2 u v)

structure Generator (n : ℕ) where
  value : Vec n → ℝ
  gradient : Vec n → Vec n
  hessian : Vec n → Matrix (Fin n) (Fin n) ℝ
  derivative : ∀ q, HasFDerivAt value (potentialDifferential (gradient q)) q
  gradient_derivative : ∀ q i, HasFDerivAt (fun x => gradient x i)
    (potentialDifferential (hessian q i)) q
  symmetric : ∀ q, (hessian q).transpose=hessian q

def generatingKick {n} (S : Generator n) (z : Phase n) : Phase n :=
  (z.1,z.2+S.gradient z.1)
def inverseGeneratingKick {n} (S : Generator n) (z : Phase n) : Phase n :=
  (z.1,z.2-S.gradient z.1)

theorem generating_kick_inverse {n} (S : Generator n) (z : Phase n) :
    inverseGeneratingKick S (generatingKick S z)=z ∧
      generatingKick S (inverseGeneratingKick S z)=z := by
  constructor <;> apply Prod.ext <;> simp [generatingKick,inverseGeneratingKick]

def kickDifferential {n} (S : Generator n) (q : Vec n) : Phase n →L[ℝ] Phase n :=
  (ContinuousLinearMap.fst ℝ (Vec n) (Vec n)).prod
    (ContinuousLinearMap.snd ℝ (Vec n) (Vec n)+
      (ContinuousLinearMap.pi (fun i => potentialDifferential (S.hessian q i))).comp
        (ContinuousLinearMap.fst ℝ (Vec n) (Vec n)))

theorem generating_kick_derivative {n} (S : Generator n) (z : Phase n) :
    HasFDerivAt (generatingKick S) (kickDifferential S z.1) z := by
  have hs := hasFDerivAt_pi.mpr (fun i => S.gradient_derivative z.1 i)
  exact hasFDerivAt_fst.prodMk
    (hasFDerivAt_snd.add (hs.comp z hasFDerivAt_fst))

theorem generating_kick_canonical {n} (S : Generator n) : IsCanonical (generatingKick S) := by
  intro z
  have hd := generating_kick_derivative S z
  refine ⟨hd.differentiableAt,?_⟩
  intro u v
  rw [hd.fderiv]
  have hs : (S.hessian z.1*ᵥu.1) ⬝ᵥ v.1=u.1 ⬝ᵥ (S.hessian z.1*ᵥv.1) := by
    rw [dotProduct_mulVec,← mulVec_transpose,S.symmetric z.1]
  have hap (w : Phase n) : kickDifferential S z.1 w=(w.1,w.2+S.hessian z.1*ᵥw.1) := by
    apply Prod.ext rfl
    ext i
    simp [kickDifferential,potentialDifferential,dotProductBilin,mulVec,dotProduct]
  rw [hap,hap]
  simp only [omega,dotProduct_add,add_dotProduct]
  rw [hs]
  ring

def inverseKickDifferential {n} (S : Generator n) (q : Vec n) : Phase n →L[ℝ] Phase n :=
  (ContinuousLinearMap.fst ℝ (Vec n) (Vec n)).prod
    (ContinuousLinearMap.snd ℝ (Vec n) (Vec n)-
      (ContinuousLinearMap.pi (fun i => potentialDifferential (S.hessian q i))).comp
        (ContinuousLinearMap.fst ℝ (Vec n) (Vec n)))

theorem inverse_generating_kick_derivative {n} (S : Generator n) (z : Phase n) :
    HasFDerivAt (inverseGeneratingKick S) (inverseKickDifferential S z.1) z := by
  have hs := hasFDerivAt_pi.mpr (fun i => S.gradient_derivative z.1 i)
  exact hasFDerivAt_fst.prodMk
    (hasFDerivAt_snd.sub (hs.comp z hasFDerivAt_fst))

theorem inverse_kick_differential_apply {n} (S : Generator n) (q : Vec n) (v : Phase n) :
    inverseKickDifferential S q v=(v.1,v.2-S.hessian q*ᵥv.1) := by
  apply Prod.ext rfl
  ext i
  simp [inverseKickDifferential,potentialDifferential,dotProductBilin,mulVec,dotProduct]

theorem inverse_generating_kick_canonical {n} (S : Generator n) :
    IsCanonical (inverseGeneratingKick S) := by
  intro z
  have hd := inverse_generating_kick_derivative S z
  refine ⟨hd.differentiableAt,?_⟩
  intro u v
  rw [hd.fderiv,inverse_kick_differential_apply,inverse_kick_differential_apply]
  have hs : (S.hessian z.1*ᵥu.1) ⬝ᵥ v.1=u.1 ⬝ᵥ (S.hessian z.1*ᵥv.1) := by
    rw [dotProduct_mulVec,← mulVec_transpose,S.symmetric z.1]
  simp only [omega,dotProduct_sub,sub_dotProduct]
  rw [hs]
  ring

/-- The Hamiltonian after a nonlinear gradient kick is constructed with
its real joint differential, including the Hessian term in its q partial. -/
def kickHamiltonian {n} (H : Observable n) (S : Generator n) : Observable n where
  value z := H.value (inverseGeneratingKick S z)
  dq z := H.dq (inverseGeneratingKick S z)-S.hessian z.1*ᵥH.dp (inverseGeneratingKick S z)
  dp z := H.dp (inverseGeneratingKick S z)
  derivative z := by
    have hd := (H.derivative (inverseGeneratingKick S z)).comp z
      (inverse_generating_kick_derivative S z)
    convert hd using 1
    · rfl
    · apply ContinuousLinearMap.ext
      intro v
      change differential (H.dq (inverseGeneratingKick S z)-S.hessian z.1*ᵥ
        H.dp (inverseGeneratingKick S z)) (H.dp (inverseGeneratingKick S z)) v=
        differential (H.dq (inverseGeneratingKick S z)) (H.dp (inverseGeneratingKick S z))
        (inverseKickDifferential S z.1 v)
      rw [inverse_kick_differential_apply]
      have hs : (S.hessian z.1*ᵥH.dp (inverseGeneratingKick S z)) ⬝ᵥv.1=
        H.dp (inverseGeneratingKick S z) ⬝ᵥ(S.hessian z.1*ᵥv.1) := by
        rw [dotProduct_mulVec,← mulVec_transpose,S.symmetric z.1]
      simp only [differential_apply,Pi.sub_apply,sub_mul,Finset.sum_sub_distrib]
      change (H.dq (inverseGeneratingKick S z) ⬝ᵥv.1-
        (S.hessian z.1*ᵥH.dp (inverseGeneratingKick S z)) ⬝ᵥv.1)+
          H.dp (inverseGeneratingKick S z) ⬝ᵥv.2=
        H.dq (inverseGeneratingKick S z) ⬝ᵥv.1+
        H.dp (inverseGeneratingKick S z) ⬝ᵥ(v.2-S.hessian z.1*ᵥv.1)
      rw [hs,dotProduct_sub]
      ring

theorem kick_hamiltonian_value {n} (H : Observable n) (S : Generator n) (z : Phase n) :
    (kickHamiltonian H S).value (generatingKick S z)=H.value z := by
  change H.value (inverseGeneratingKick S (generatingKick S z))=H.value z
  rw [(generating_kick_inverse S z).1]

theorem omega_sub_left {n} (u v w : Phase n) : omega (u-v) w=omega u w-omega v w := by
  simp only [omega,Prod.fst_sub,Prod.snd_sub,sub_dotProduct]
  ring

/-- A canonical Jacobian is invertible in finite dimensions. The proof
uses nondegeneracy, rather than an invertibility flag on the map. -/
theorem canonical_derivative_bijective {n} (f : Phase n → Phase n)
    (canonical : IsCanonical f) (z : Phase n) : Function.Bijective (fderiv ℝ f z) := by
  have hi : Function.Injective (fderiv ℝ f z) := by
    intro u v he
    have hz : u-v=0 := by
      apply omega_nondegenerate
      intro w
      have hh := (canonical z).2 (u-v) w
      rw [map_sub,he,sub_self] at hh
      simpa [omega] using hh.symm
    exact sub_eq_zero.mp hz
  exact ⟨hi,LinearMap.surjective_of_injective hi⟩

theorem canonical_hamiltonian_vector {n} (f : Phase n → Phase n)
    (canonical : IsCanonical f) (H K : Observable n)
    (transformed : ∀ z, K.value (f z)=H.value z) (z : Phase n) :
    fderiv ℝ f z (hamiltonianVector H z)=hamiltonianVector K (f z) := by
  have hd := (K.derivative (f z)).comp z (canonical z).1.hasFDerivAt
  have he : K.value ∘ f=H.value := funext transformed
  rw [he] at hd
  have hc := hd.unique (H.derivative z)
  have hz : fderiv ℝ f z (hamiltonianVector H z)-hamiltonianVector K (f z)=0 := by
    apply omega_nondegenerate
    intro v
    obtain ⟨w,rfl⟩ := (canonical_derivative_bijective f canonical z).2 v
    rw [omega_sub_left,(canonical z).2,hamiltonian_symplectic,hamiltonian_symplectic]
    have hh := congrArg (fun A : Phase n →L[ℝ] ℝ => A w) hc
    exact sub_eq_zero.mpr (by simpa using hh.symm)
  exact sub_eq_zero.mp hz

def mapCurve {n} (f : Phase n → Phase n) (differentiable : ∀ z, DifferentiableAt ℝ f z)
    (c : Curve n) : Curve n where
  point t := f (c.point t)
  tangent t := fderiv ℝ f (c.point t) (c.tangent t)
  derivative t := (differentiable (c.point t)).hasFDerivAt.comp_hasDerivAt t (c.derivative t)

/-- Canonical covariance transports actual Hamilton solutions, with a
value-level transformed Hamiltonian and a separately checked chain rule. -/
theorem canonical_hamilton_transport {n} (f : Phase n → Phase n)
    (canonical : IsCanonical f) (H K : Observable n)
    (transformed : ∀ z, K.value (f z)=H.value z) (c : Curve n) (D : Set ℝ)
    (law : HamiltonOn H c D) :
    HamiltonOn K (mapCurve f (fun z => (canonical z).1) c) D := by
  intro t ht
  change fderiv ℝ f (c.point t) (c.tangent t)=hamiltonianVector K (f (c.point t))
  rw [law t ht]
  exact canonical_hamiltonian_vector f canonical H K transformed (c.point t)

theorem canonical_hamilton_iff {n} (f : Phase n → Phase n)
    (canonical : IsCanonical f) (H K : Observable n)
    (transformed : ∀ z, K.value (f z)=H.value z) (c : Curve n) (D : Set ℝ) :
    HamiltonOn K (mapCurve f (fun z => (canonical z).1) c) D ↔ HamiltonOn H c D := by
  constructor
  · intro law t ht
    apply (canonical_derivative_bijective f canonical (c.point t)).1
    exact (law t ht).trans (canonical_hamiltonian_vector f canonical H K transformed (c.point t)).symm
  · exact canonical_hamilton_transport f canonical H K transformed c D

theorem differential_hamiltonian_vector {n} (F H : Observable n) (z : Phase n) :
    differential (F.dq z) (F.dp z) (hamiltonianVector H z)=bracket F H z := by
  simp [differential_apply,hamiltonianVector,bracket,mul_neg,Finset.sum_sub_distrib,
    Finset.sum_neg_distrib,sub_eq_add_neg,Finset.sum_add_distrib]

/-- The same actual canonical derivative preserves Poisson brackets for
corresponding observables. All four value functions are tied explicitly. -/
theorem canonical_poisson_covariance {n} (f : Phase n → Phase n)
    (canonical : IsCanonical f) (F H G K : Observable n)
    (observe : ∀ z, G.value (f z)=F.value z)
    (hamiltonian : ∀ z, K.value (f z)=H.value z) (z : Phase n) :
    bracket F H z=bracket G K (f z) := by
  have hd := (G.derivative (f z)).comp z (canonical z).1.hasFDerivAt
  have he : G.value ∘ f=F.value := funext observe
  rw [he] at hd
  have hh := congrArg (fun A : Phase n →L[ℝ] ℝ => A (hamiltonianVector H z))
    (hd.unique (F.derivative z))
  change differential (G.dq (f z)) (G.dp (f z))
      (fderiv ℝ f z (hamiltonianVector H z))=
    differential (F.dq z) (F.dp z) (hamiltonianVector H z) at hh
  rw [canonical_hamiltonian_vector f canonical H K hamiltonian z,
    differential_hamiltonian_vector,differential_hamiltonian_vector] at hh
  exact hh.symm

theorem kick_hamilton_equivalence {n} (H : Observable n) (S : Generator n)
    (c : Curve n) (D : Set ℝ) :
    HamiltonOn (kickHamiltonian H S)
      (mapCurve (generatingKick S) (fun z => (generating_kick_canonical S z).1) c) D ↔
        HamiltonOn H c D := by
  exact canonical_hamilton_iff _ (generating_kick_canonical S) H (kickHamiltonian H S)
    (kick_hamiltonian_value H S) c D

theorem kick_poisson_covariance {n} (F H : Observable n) (S : Generator n) (z : Phase n) :
    bracket F H z=bracket (kickHamiltonian F S) (kickHamiltonian H S) (generatingKick S z) := by
  exact canonical_poisson_covariance _ (generating_kick_canonical S) F H
    (kickHamiltonian F S) (kickHamiltonian H S)
    (kick_hamiltonian_value F S) (kick_hamiltonian_value H S) z

end
end PhysHorizon.Canonical
