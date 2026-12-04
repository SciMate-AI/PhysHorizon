module

public import PhysHorizon.Orbits
public import Mathlib.Analysis.SpecialFunctions.Pow.Deriv

/-! An actual finite-time radial Kepler collision. Smoothness is only
claimed before the singular event; radius and time are not free variables.
All positive scales and collision times are quantified. -/
set_option autoImplicit false
set_option maxHeartbeats 2000000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.RadialCollision
noncomputable section
open Filter
open scoped Topology

def radius (a T t : ℝ) := a*(T-t)^((2:ℝ)/3)
def speed (a T t : ℝ) := -(2*a/3)*(T-t)^((-1:ℝ)/3)
def acceleration (a T t : ℝ) := -(2*a/9)*(T-t)^((-4:ℝ)/3)
def mu (a : ℝ) := 2*a^3/9

theorem radius_derivative (a T t : ℝ) (before : t<T) :
    HasDerivAt (radius a T) (speed a T t) t := by
  have ht : HasDerivAt (fun s : ℝ => T-s) (-1) t := by simpa using (hasDerivAt_id t).const_sub T
  have hh := (ht.rpow_const (p := (2:ℝ)/3) (Or.inl (sub_pos.mpr before).ne')).const_mul a
  convert hh using 1
  · rfl
  · dsimp [speed]
    norm_num
    <;> ring

theorem speed_derivative (a T t : ℝ) (before : t<T) :
    HasDerivAt (speed a T) (acceleration a T t) t := by
  have ht : HasDerivAt (fun s : ℝ => T-s) (-1) t := by simpa using (hasDerivAt_id t).const_sub T
  have hh := (ht.rpow_const (p := (-1:ℝ)/3) (Or.inl (sub_pos.mpr before).ne')).const_mul (-(2*a/3))
  convert hh using 1
  · rfl
  · dsimp [acceleration]
    norm_num
    <;> ring

theorem inverse_square (a T t : ℝ) (ha : 0<a) (before : t<T) :
    0<radius a T t ∧ acceleration a T t= -mu a/(radius a T t)^2 := by
  have hy := sub_pos.mpr before
  have hp := Real.rpow_pos_of_pos hy ((4:ℝ)/3)
  have hs : (radius a T t)^2=a^2*(T-t)^((4:ℝ)/3) := by
    rw [radius,mul_pow,← Real.rpow_mul_natCast hy.le]
    norm_num
  refine ⟨mul_pos ha (Real.rpow_pos_of_pos hy _),?_⟩
  rw [acceleration,hs,show (-4:ℝ)/3= -((4:ℝ)/3) by ring,Real.rpow_neg hy.le]
  dsimp [mu]
  field_simp [ha.ne',hp.ne']
  <;> ring

theorem collapse_at (a T : ℝ) : radius a T T=0 := by norm_num [radius]

theorem finite_collision_limit (a T : ℝ) :
    Tendsto (radius a T) (𝓝[<] T) (𝓝 0) := by
  have h : ContinuousAt (radius a T) T := by
    unfold radius
    have hp : Continuous (fun x : ℝ => x^((2:ℝ)/3)) := Real.continuous_rpow_const (by norm_num)
    exact continuousAt_const.mul (hp.continuousAt.comp (by fun_prop))
  simpa [collapse_at] using h.continuousWithinAt.tendsto (s := Set.Iio T)

theorem inward (a T t : ℝ) (ha : 0<a) (before : t<T) : speed a T t<0 := by
  dsimp [speed]
  exact mul_neg_of_neg_of_pos (by linarith) (Real.rpow_pos_of_pos (sub_pos.mpr before) _)

end
end PhysHorizon.RadialCollision
