module

public import PhysHorizon.Coordinates

/-! Saint-Venant compatibility is derived for a displacement with genuine
derivatives through order three. It is necessary for a displacement strain;
global sufficiency requires topology and boundary conditions and is separate. -/
set_option autoImplicit false
set_option maxHeartbeats 2000000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.StrainCompatibility
noncomputable section
open PhysHorizon.Newton PhysHorizon.Coordinates PhysHorizon.Analytical Matrix

structure Displacement (n : ℕ) where
  map : Map n n
  third : Vec n → Fin n → Fin n → Fin n → Fin n → ℝ
  derivative : ∀ x a i j, HasFDerivAt (fun y => map.hessian y a i j)
    (potentialDifferential (third x a i j)) x
  last_symmetric : ∀ x a i j k, third x a i j k=third x a i k j
  first_symmetric : ∀ x a i j k, third x a i j k=third x a j i k

def strain {n : ℕ} (u : Displacement n) (x : Vec n) (i j : Fin n) :=
  (u.map.jacobian x i j+u.map.jacobian x j i)/2
def strainGradient {n : ℕ} (u : Displacement n) (x : Vec n) (i j k : Fin n) :=
  (u.map.hessian x i j k+u.map.hessian x j i k)/2
def strainSecond {n : ℕ} (u : Displacement n) (x : Vec n) (i j k l : Fin n) :=
  (u.third x i j k l+u.third x j i k l)/2

theorem strain_derivative {n : ℕ} (u : Displacement n) (x : Vec n) (i j : Fin n) :
    HasFDerivAt (fun y => strain u y i j) (potentialDifferential (strainGradient u x i j)) x := by
  convert ((u.map.jacobian_derivative x i j).add (u.map.jacobian_derivative x j i)).mul_const (1/2) using 1
  · funext y; dsimp [strain]; ring
  · apply ContinuousLinearMap.ext
    intro v
    simp [potentialDifferential,dotProductBilin,dotProduct,strainGradient,
      add_mul,Finset.sum_add_distrib,div_mul_eq_mul_div,Finset.sum_div]
    rw [← Finset.sum_div,Finset.sum_add_distrib]
    ring

theorem strain_second_derivative {n : ℕ} (u : Displacement n) (x : Vec n) (i j k : Fin n) :
    HasFDerivAt (fun y => strainGradient u y i j k)
      (potentialDifferential (strainSecond u x i j k)) x := by
  convert ((u.derivative x i j k).add (u.derivative x j i k)).mul_const (1/2) using 1
  · funext y; dsimp [strainGradient]; ring
  · apply ContinuousLinearMap.ext
    intro v
    simp [potentialDifferential,dotProductBilin,dotProduct,strainSecond,
      add_mul,Finset.sum_add_distrib,div_mul_eq_mul_div,Finset.sum_div]
    rw [← Finset.sum_div,Finset.sum_add_distrib]
    ring

theorem saint_venant {n : ℕ} (u : Displacement n) (x : Vec n) (i j k l : Fin n) :
    strainSecond u x i j k l+strainSecond u x k l i j-
      strainSecond u x i k j l-strainSecond u x j l i k=0 := by
  have h1 : u.third x i j k l=u.third x i k j l := u.first_symmetric x i j k l
  have h2 : u.third x j i k l=u.third x j l i k :=
    (u.first_symmetric x j i k l).trans ((u.last_symmetric x j k i l).trans
      ((u.first_symmetric x j k l i).trans (u.last_symmetric x j l k i)))
  have h3 : u.third x k l i j=u.third x k i j l :=
    (u.first_symmetric x k l i j).trans (u.last_symmetric x k i l j)
  have h4 : u.third x l k i j=u.third x l j i k :=
    (u.first_symmetric x l k i j).trans ((u.last_symmetric x l i k j).trans
      (u.first_symmetric x l i j k))
  dsimp [strainSecond]
  rw [h1,h2,h3,h4]
  ring

end
end PhysHorizon.StrainCompatibility
