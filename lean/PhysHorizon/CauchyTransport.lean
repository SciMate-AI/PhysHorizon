module

public import PhysHorizon.FluidTransport
public import PhysHorizon.MaterialTransport

/-! Cauchy stress, mechanical power and compressible total-energy transport.
Actual differentiable stresses, heat flux and internal energy are inputs;
kinetic and total conservation forms are derived with the mass equation.
Constitutive closure is explicit and may remain unspecified. -/
set_option autoImplicit false
set_option maxHeartbeats 3000000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.CauchyTransport
noncomputable section
open PhysHorizon.Newton PhysHorizon.Continuum PhysHorizon.FluidTransport Matrix Finset

abbrev Stress (n : ℕ) := Fin n → Fin n → ScalarField n
def stressDivergence {n : ℕ} (T : Stress n) (z : SpaceTime n) : Vec n :=
  fun i => ∑ j, (T i j).grad z j
def powerFlux {n : ℕ} (T : Stress n) (v : VectorField n) : VectorField n :=
  fun j => sumField (fun i => (T i j).mul (v i))
def stressPower {n : ℕ} (T : Stress n) (v : VectorField n) (z : SpaceTime n) :=
  ∑ i, ∑ j, (T i j).value z*(v i).grad z j

theorem stress_power_identity {n : ℕ} (T : Stress n) (v : VectorField n) (z : SpaceTime n) :
    divergence (powerFlux T v) z=
      (∑ i, (v i).value z*stressDivergence T z i)+stressPower T v z := by
  simp only [divergence,powerFlux,sumField,ScalarField.mul,Finset.sum_add_distrib,
    stressDivergence,stressPower,Finset.mul_sum]
  rw [Finset.sum_comm (f := fun j i => (v i).value z*(T i j).grad z j),
    Finset.sum_comm (f := fun j i => (T i j).value z*(v i).grad z j)]
  simp only [mul_comm]
  ring

def Momentum {n : ℕ} (rho : ScalarField n) (v : VectorField n) (T : Stress n)
    (body : SpaceTime n → Vec n) (D : Set (SpaceTime n)) : Prop :=
  ∀ z∈D, ∀ i, rho.value z*material v (v i) z=body z i+stressDivergence T z i

theorem momentum_conservative {n : ℕ} (rho : ScalarField n) (v : VectorField n) (T : Stress n)
    (body : SpaceTime n → Vec n) (D : Set (SpaceTime n)) (mass : Continuity rho v D) :
    Momentum rho v T body D ↔
      ∀ z∈D, ∀ i, (rho.mul (v i)).dt z+divergence (momentumFlux rho v i) z=
        body z i+stressDivergence T z i := by
  simp_rw [compressible_momentum_identity]
  constructor <;> intro h z hz i <;> simpa [mass z hz] using h z hz i

theorem kinetic_power {n : ℕ} (rho : ScalarField n) (v : VectorField n) (T : Stress n)
    (body : SpaceTime n → Vec n) (D : Set (SpaceTime n)) (law : Momentum rho v T body D)
    (z : SpaceTime n) (hz : z∈D) :
    rho.value z*material v (kinetic v) z=
      (∑ i, (v i).value z*body z i)+divergence (powerFlux T v) z-stressPower T v z := by
  rw [material_kinetic,stress_power_identity]
  simp only [Finset.mul_sum]
  have hh := Finset.sum_congr rfl (fun i (_ : i∈Finset.univ) =>
    congrArg (fun a : ℝ => (v i).value z*a) (law z hz i))
  simp only [mul_add,Finset.sum_add_distrib] at hh
  simp_rw [mul_left_comm (rho.value z)]
  linarith [hh]

def InternalEnergy {n : ℕ} (rho e : ScalarField n) (v : VectorField n) (T : Stress n)
    (heat : VectorField n) (supply : SpaceTime n → ℝ) (D : Set (SpaceTime n)) : Prop :=
  ∀ z∈D, rho.value z*material v e z=
    stressPower T v z-divergence heat z+supply z

def totalEnergy {n : ℕ} (e : ScalarField n) (v : VectorField n) := addField e (kinetic v)

theorem total_energy {n : ℕ} (rho e : ScalarField n) (v : VectorField n) (T : Stress n)
    (body : SpaceTime n → Vec n) (heat : VectorField n) (supply : SpaceTime n → ℝ)
    (D : Set (SpaceTime n)) (mass : Continuity rho v D) (momentum : Momentum rho v T body D)
    (thermal : InternalEnergy rho e v T heat supply D) (z : SpaceTime n) (hz : z∈D) :
    (rho.mul (totalEnergy e v)).dt z+divergence (massFlux (rho.mul (totalEnergy e v)) v) z=
      (∑ i, (v i).value z*body z i)+divergence (powerFlux T v) z-divergence heat z+supply z := by
  have hp := kinetic_power rho v T body D momentum z hz
  have ht := thermal z hz
  have hc (f : ScalarField n) :
      (rho.mul f).dt z+divergence (massFlux (rho.mul f) v) z=
        rho.value z*material v f z+f.value z*(rho.dt z+divergence (massFlux rho v) z) := by
    rw [flux_product,flux_product]
    simp [ScalarField.mul,material,mul_add,add_mul,Finset.mul_sum,
      Finset.sum_add_distrib,mul_comm,mul_left_comm,mul_assoc]
    ring
  rw [hc,mass z hz,mul_zero,add_zero]
  have hadd : material v (totalEnergy e v) z=material v e z+material v (kinetic v) z := by
    simp [totalEnergy,material,addField,add_mul,Finset.sum_add_distrib]
    ring
  rw [hadd,mul_add,hp,ht]
  ring

def pressureStress {n : ℕ} (p : ScalarField n) : Stress n :=
  fun i j => if i=j then scaleField (-1) p else constantField 0

theorem pressure_divergence {n : ℕ} (p : ScalarField n) (z : SpaceTime n) (i : Fin n) :
    stressDivergence (pressureStress p) z i= -p.grad z i := by
  have he (j : Fin n) : (pressureStress p i j).grad z j=
      if i=j then -p.grad z j else 0 := by
    by_cases h : i=j <;> simp [pressureStress,h,scaleField,constantField,ScalarField.mul]
  simp [stressDivergence,he]

theorem pressure_power {n : ℕ} (p : ScalarField n) (v : VectorField n) (z : SpaceTime n) :
    stressPower (pressureStress p) v z= -p.value z*divergence v z := by
  have he (i j : Fin n) : (pressureStress p i j).value z=
      if i=j then -p.value z else 0 := by
    by_cases h : i=j <;> simp [pressureStress,h,scaleField,constantField,ScalarField.mul]
  simp [stressPower,he,divergence,Finset.mul_sum,ite_mul]

theorem euler_cauchy_iff {n : ℕ} (rho : ScalarField n) (v : VectorField n) (p : ScalarField n)
    (body : SpaceTime n → Vec n) (D : Set (SpaceTime n)) :
    Momentum rho v (pressureStress p) body D ↔ MomentumLaw rho v p body D := by
  simp only [Momentum,MomentumLaw,pressure_divergence,sub_eq_add_neg]

end
end PhysHorizon.CauchyTransport
