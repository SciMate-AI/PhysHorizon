module

public import PhysHorizon.StrainCompatibility
public import PhysHorizon.DifferentialGeometry

/-! Sufficient infinitesimal-strain compatibility on an open convex chart.
Two applications of the Poincare lemma construct rotation and displacement.
The strain tensor is supplied, the displacement is not a premise. -/
set_option autoImplicit false
set_option maxHeartbeats 3500000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.CompatibleStrain
noncomputable section
open PhysHorizon.Newton PhysHorizon.Analytical Matrix Finset

def dual {n : ℕ} : Vec n →L[ℝ] (Vec n →L[ℝ] ℝ) :=
  LinearMap.toContinuousLinearMap {
    toFun := potentialDifferential
    map_add' := by intros; ext v; simp [potentialDifferential,dotProductBilin,dotProduct,add_mul,Finset.sum_add_distrib]
    map_smul' := by intros; ext v; simp [potentialDifferential,dotProductBilin,dotProduct,Finset.mul_sum,mul_assoc] }

theorem vector_derivative {n : ℕ} (f : Vec n → Vec n) (J : Matrix (Fin n) (Fin n) ℝ) (x : Vec n)
    (derivatives : ∀ i, HasFDerivAt (fun y => f y i) (potentialDifferential (J i)) x) :
    HasFDerivAt f J.mulVecLin.toContinuousLinearMap x := by
  convert hasFDerivAt_pi.mpr derivatives using 1
  apply ContinuousLinearMap.ext
  intro v
  ext i
  simp [potentialDifferential,dotProductBilin,dotProduct,mulVec]

theorem vector_potential {n : ℕ} (D : Set (Vec n)) (convex : Convex ℝ D) (openD : IsOpen D)
    (f : Vec n → Vec n) (J : Vec n → Matrix (Fin n) (Fin n) ℝ)
    (derivatives : ∀ x∈D, HasFDerivAt f (J x).mulVecLin.toContinuousLinearMap x)
    (symmetric : ∀ x∈D, (J x).transpose=J x) :
    ∃ U : Vec n → ℝ, ∀ x∈D, HasFDerivAt U (potentialDifferential (f x)) x := by
  have hd (x : Vec n) (hx : x∈D) := (dual (n := n)).hasFDerivAt.comp x (derivatives x hx)
  apply DifferentialGeometry.closed_one_form_primitive D convex openD (fun x => potentialDifferential (f x))
    (fun x hx => (hd x hx).differentiableAt.differentiableWithinAt)
  intro x hx u v
  change ((fderiv ℝ (fun x => dual (f x)) x) u) v=((fderiv ℝ (fun x => dual (f x)) x) v) u
  have hdx : HasFDerivAt (fun y => dual (f y))
      (dual.comp (J x).mulVecLin.toContinuousLinearMap) x := by
    convert hd x hx using 1
    rfl
  rw [hdx.fderiv]
  simp [dual,potentialDifferential,dotProductBilin,dotProduct,mulVec,Finset.sum_mul]
  rw [Finset.sum_comm]
  apply Finset.sum_congr rfl
  intro i _
  apply Finset.sum_congr rfl
  intro j _
  have hs := congrFun (congrFun (symmetric x hx) i) j
  simp only [Matrix.transpose_apply] at hs
  rw [hs]
  ring

structure Strain (n : ℕ) where
  value : Vec n → Matrix (Fin n) (Fin n) ℝ
  first : Vec n → Fin n → Fin n → Vec n
  second : Vec n → Fin n → Fin n → Fin n → Vec n
  derivative : ∀ x i j, HasFDerivAt (fun y => value y i j) (potentialDifferential (first x i j)) x
  first_derivative : ∀ x i j k, HasFDerivAt (fun y => first y i j k) (potentialDifferential (second x i j k)) x
  symmetric : ∀ x i j, value x i j=value x j i

def Compatible {n : ℕ} (E : Strain n) (D : Set (Vec n)) : Prop :=
  ∀ x∈D, ∀ i j k l, E.second x i k j l-E.second x j k i l=
    E.second x i l j k-E.second x j l i k

/-- The necessity and sufficiency interfaces share the same strain object. -/
def ofDisplacement {n : ℕ} (u : StrainCompatibility.Displacement n) : Strain n where
  value x i j := StrainCompatibility.strain u x i j
  first x i j := StrainCompatibility.strainGradient u x i j
  second x i j := StrainCompatibility.strainSecond u x i j
  derivative := StrainCompatibility.strain_derivative u
  first_derivative := StrainCompatibility.strain_second_derivative u
  symmetric x i j := by dsimp [StrainCompatibility.strain]; ring

theorem displacement_compatible {n : ℕ} (u : StrainCompatibility.Displacement n)
    (D : Set (Vec n)) : Compatible (ofDisplacement u) D := by
  intro x _ i j k l
  have hs := u.last_symmetric
  have hf := u.first_symmetric
  dsimp [ofDisplacement,StrainCompatibility.strainSecond]
  have h1 := hs x i k j l
  have h2 := hs x j k i l
  have h3 := hf x k i j l
  have h4 := hf x l i j k
  have h5 := hs x k j i l
  have h6 := hs x l j i k
  have h7 := hf x k j l i
  have h8 := hf x l j k i
  have h9 : u.third x i k j l=u.third x i l j k :=
    (hf x i k j l).trans ((hs x i j k l).trans (hf x i j l k))
  have h10 : u.third x j k i l=u.third x j l i k :=
    (hf x j k i l).trans ((hs x j i k l).trans (hf x j i l k))
  linarith

def rotationGradient {n : ℕ} (E : Strain n) (x : Vec n) (i j k : Fin n) :=
  E.first x i k j-E.first x j k i

theorem first_symmetric {n : ℕ} (E : Strain n) (x : Vec n) (i j k : Fin n) :
    E.first x i j k=E.first x j i k := by
  have he : (fun y => E.value y i j)=(fun y => E.value y j i) := funext (fun y => E.symmetric y i j)
  have hd := E.derivative x i j
  rw [he] at hd
  have hh := congrArg (fun L : Vec n →L[ℝ] ℝ => L (Pi.single k 1)) (hd.unique (E.derivative x j i))
  simpa [potentialDifferential,dotProductBilin,dotProduct,Pi.single_apply,mul_ite] using hh

/-- Curl-Curl compatibility is a closed rotation-gradient condition. It is
used to construct the missing skew part, not to assume a displacement. -/
theorem displacement_exists {n : ℕ} (E : Strain n) (D : Set (Vec n))
    (convex : Convex ℝ D) (openD : IsOpen D) (compatible : Compatible E D) :
    ∃ (u : Vec n → Vec n) (J : Vec n → Matrix (Fin n) (Fin n) ℝ),
      (∀ x∈D, HasFDerivAt u (J x).mulVecLin.toContinuousLinearMap x) ∧
      ∀ x∈D, ∀ i j, ((J x) i j+(J x) j i)/2=E.value x i j := by
  have hrot (i j : Fin n) : ∃ W : Vec n → ℝ, ∀ x∈D,
      HasFDerivAt W (potentialDifferential (rotationGradient E x i j)) x := by
    apply vector_potential D convex openD (fun x => rotationGradient E x i j)
      (fun x k l => E.second x i k j l-E.second x j k i l)
    · intro x _
      apply vector_derivative
      intro k
      convert (E.first_derivative x i k j).sub (E.first_derivative x j k i) using 1
      · rfl
      · apply ContinuousLinearMap.ext
        intro v
        simp [potentialDifferential,dotProductBilin,dotProduct,sub_mul,Finset.sum_sub_distrib]
    · intro x hx
      ext k l
      exact compatible x hx i j l k
  choose W hW using hrot
  let G : Vec n → Matrix (Fin n) (Fin n) ℝ :=
    fun x i j => E.value x i j+(W i j x-W j i x)/2
  let dG : Vec n → Fin n → Fin n → Vec n :=
    fun x i j k => E.first x i j k+rotationGradient E x i j k
  have hdG (x : Vec n) (hx : x∈D) (i j : Fin n) :
      HasFDerivAt (fun y => G y i j) (potentialDifferential (dG x i j)) x := by
    convert (E.derivative x i j).add (((hW i j x hx).sub (hW j i x hx)).mul_const (1/2:ℝ)) using 1
    · funext y; dsimp [G]; ring
    · apply ContinuousLinearMap.ext
      intro v
      simp [G,dG,rotationGradient,potentialDifferential,dotProductBilin,dotProduct,
        sub_mul,add_mul,Finset.sum_add_distrib,Finset.sum_sub_distrib,Finset.sum_mul]
      ring
  have hu (i : Fin n) : ∃ u : Vec n → ℝ, ∀ x∈D,
      HasFDerivAt u (potentialDifferential (G x i)) x := by
    apply vector_potential D convex openD (fun x => G x i) (fun x => dG x i)
      (fun x hx => vector_derivative _ _ x (hdG x hx i))
    intro x _
    ext j k
    dsimp [dG,rotationGradient,Matrix.transpose]
    rw [first_symmetric E x k j i]
    ring
  choose u hdu using hu
  refine ⟨fun x i => u i x,G,fun x hx => vector_derivative _ _ x (fun i => hdu i x hx),?_⟩
  intro x _ i j
  dsimp [G]
  rw [E.symmetric x j i]
  ring

end
end PhysHorizon.CompatibleStrain
