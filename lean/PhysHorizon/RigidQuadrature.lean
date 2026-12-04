module

public import PhysHorizon.RigidDynamics
public import PhysHorizon.TopQuadrature

/-! General free asymmetric Euler dynamics reduced to an elliptic integral.
The reduction retains both invariant levels and the signs of the components.
It is valid for arbitrary distinct outer principal moments, not only a
symmetric top or a linearized perturbation. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.RigidQuadrature
noncomputable section
open PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.RigidDynamics Matrix

def twiceEnergy (A B C : ℝ) (x : Vec 3) := A*(x 0)^2+B*(x 1)^2+C*(x 2)^2
def momentumSquare (A B C : ℝ) (x : Vec 3) := A^2*(x 0)^2+B^2*(x 1)^2+C^2*(x 2)^2
def firstSquare (A B C E L u : ℝ) := (C*E-L-B*(C-B)*u^2)/(A*(C-A))
def thirdSquare (A B C E L u : ℝ) := (L-A*E-B*(B-A)*u^2)/(C*(C-A))
def polynomial (A B C E L u : ℝ) :=
  ((C-A)/B)^2*firstSquare A B C E L u*thirdSquare A B C E L u

theorem square_reconstruction (A B C : ℝ) (hA : A≠0) (hC : C≠0)
    (distinct : C-A≠0) (x : Vec 3) :
    firstSquare A B C (twiceEnergy A B C x) (momentumSquare A B C x) (x 1)=(x 0)^2 ∧
    thirdSquare A B C (twiceEnergy A B C x) (momentumSquare A B C x) (x 1)=(x 2)^2 := by
  constructor <;> dsimp [firstSquare,thirdSquare,twiceEnergy,momentumSquare] <;>
    field_simp [hA,hC,distinct] <;> ring

theorem invariant_levels (A B C : ℝ) (w : Spin)
    (law : EulerLaw (Matrix.diagonal (![A,B,C]:Vec 3)) w (fun _ => 0)) (t : ℝ) :
    twiceEnergy A B C (w.omega t)=twiceEnergy A B C (w.omega 0) ∧
    momentumSquare A B C (w.omega t)=momentumSquare A B C (w.omega 0) := by
  have hEd (s : ℝ) : HasDerivAt (rotationalEnergy (Matrix.diagonal (![A,B,C]:Vec 3)) w) 0 s := by
    simpa using energy_derivative (Matrix.diagonal (![A,B,C]:Vec 3)) (by simp) w _ law s
  have hLd (s : ℝ) : HasDerivAt (fun u => squared (angularMomentum (Matrix.diagonal (![A,B,C]:Vec 3)) w u)) 0 s := by
    simpa using momentum_square_derivative (Matrix.diagonal (![A,B,C]:Vec 3)) w _ law s
  have he := is_const_of_deriv_eq_zero (fun s => (hEd s).differentiableAt) (fun s => (hEd s).deriv) t 0
  have hl := is_const_of_deriv_eq_zero (fun s => (hLd s).differentiableAt) (fun s => (hLd s).deriv) t 0
  constructor
  · dsimp [rotationalEnergy,angularMomentum] at he
    simp [Matrix.mulVec,dotProduct,Fin.sum_univ_succ] at he
    dsimp [twiceEnergy]
    nlinarith [he]
  · simp [momentumSquare,angularMomentum,Matrix.mulVec,squared,dotProduct,
      Fin.sum_univ_succ] at hl ⊢
    nlinarith [hl]

theorem reduced_equation (A B C : ℝ) (hA : A≠0) (hB : B≠0) (hC : C≠0)
    (distinct : C-A≠0) (w : Spin)
    (law : EulerLaw (Matrix.diagonal (![A,B,C]:Vec 3)) w (fun _ => 0)) (t : ℝ) :
    (w.alpha t 1)^2=polynomial A B C (twiceEnergy A B C (w.omega 0))
      (momentumSquare A B C (w.omega 0)) (w.omega t 1) := by
  have hy := ((diagonal_components A B C w (fun _ => 0)).mp law t).2.1
  change B*w.alpha t 1+(A-C)*w.omega t 2*w.omega t 0=0 at hy
  have hy' : w.alpha t 1=((C-A)/B)*w.omega t 0*w.omega t 2 := by
    field_simp [hB]
    linear_combination hy
  obtain ⟨hE,hL⟩ := invariant_levels A B C w law t
  obtain ⟨hx,hz⟩ := square_reconstruction A B C hA hC distinct (w.omega t)
  dsimp [polynomial]
  rw [← hE,← hL,hx,hz,hy']
  ring

theorem allowed_component (A B C E L u rate : ℝ)
    (law : rate^2=polynomial A B C E L u) : 0≤polynomial A B C E L u := by
  rw [← law]; positivity

theorem turning_component (A B C E L u rate : ℝ)
    (law : rate^2=polynomial A B C E L u) : polynomial A B C E L u=0 ↔ rate=0 := by
  rw [← law]; exact sq_eq_zero_iff

/-- The complete invariant intersection is reconstructed with independent
sign choices. Squared components alone are not an angular-velocity state. -/
theorem signed_reconstruction (x : Vec 3) :
    ∃ s1 s3 : ℝ, (s1=1 ∨ s1= -1) ∧ (s3=1 ∨ s3= -1) ∧
      x 0=s1*Real.sqrt ((x 0)^2) ∧ x 2=s3*Real.sqrt ((x 2)^2) := by
  refine ⟨if 0≤x 0 then 1 else -1,if 0≤x 2 then 1 else -1,?_,?_,?_,?_⟩
  · split_ifs <;> simp
  · split_ifs <;> simp
  · rw [Real.sqrt_sq_eq_abs]; split_ifs with h
    · simp [abs_of_nonneg h]
    · simp [abs_of_neg (lt_of_not_ge h)]
  · rw [Real.sqrt_sq_eq_abs]; split_ifs with h
    · simp [abs_of_nonneg h]
    · simp [abs_of_neg (lt_of_not_ge h)]

theorem elliptic_clock (A B C : ℝ) (hA : A≠0) (hB : B≠0) (hC : C≠0)
    (distinct : C-A≠0) (w : Spin)
    (law : EulerLaw (Matrix.diagonal (![A,B,C]:Vec 3)) w (fun _ => 0))
    (u0 t : ℝ) (ascending : 0≤w.alpha t 1)
    (regular : 0<polynomial A B C (twiceEnergy A B C (w.omega 0))
      (momentumSquare A B C (w.omega 0)) (w.omega t 1))
    (integrable : IntervalIntegrable (fun u => 1/Real.sqrt
      (polynomial A B C (twiceEnergy A B C (w.omega 0))
        (momentumSquare A B C (w.omega 0)) u)) MeasureTheory.volume u0 (w.omega t 1)) :
    HasDerivAt (fun s => TopQuadrature.quadrature
      (polynomial A B C (twiceEnergy A B C (w.omega 0))
        (momentumSquare A B C (w.omega 0))) 1 u0 (w.omega s 1)) 1 t := by
  apply TopQuadrature.branch_clock _ (by unfold polynomial firstSquare thirdSquare; fun_prop)
    1 u0 t one_ne_zero (fun s => w.omega s 1) regular integrable
  have hr := reduced_equation A B C hA hB hC distinct w law t
  have hs : w.alpha t 1=Real.sqrt (polynomial A B C
      (twiceEnergy A B C (w.omega 0)) (momentumSquare A B C (w.omega 0)) (w.omega t 1)) := by
    rw [← hr,Real.sqrt_sq ascending]
  simpa [← hs] using w.derivative t 1

end
end PhysHorizon.RigidQuadrature
