module

public import PhysHorizon.CoarseGraining
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Bounds

/-! A dynamic many-to-one Horizon link with no assumed variance/tube bound.
Two actual harmonic particles with frequencies w+-d project to a center.
The retained center and hidden separation form an exact closed extended
system; dropping separation gives explicit all-time approximation bounds.
The caller, rather than the system, chooses any observation time or budget. -/

set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.MomentDynamics
noncomputable section
open PhysHorizon.Newton PhysHorizon.Mechanics PhysHorizon.Bodies
open PhysHorizon.CoarseGraining Matrix Finset

def particles (A w d : ℝ) (j : Fin 2) : Motion 1 :=
  harmonic ((![w+d,w-d]:Vec 2) j) ![A] 0
def center (A w d : ℝ) : Motion 1 :=
  (equalPair 1 (by norm_num)).motion (particles A w d)
def macroMotion (A w : ℝ) : Motion 1 := harmonic w ![A] 0
def hidden (A w d t : ℝ) :=
  ((particles A w d 0).position t 0-(particles A w d 1).position t 0)/2

def separation (A w d : ℝ) : Motion 1 where
  position t _ := hidden A w d t
  velocity t _ := ((particles A w d 0).velocity t 0-(particles A w d 1).velocity t 0)/2
  acceleration t _ :=
    ((particles A w d 0).acceleration t 0-(particles A w d 1).acceleration t 0)/2
  position_derivative t _ :=
    ((particles A w d 0).position_derivative t 0).sub
      ((particles A w d 1).position_derivative t 0) |>.div_const 2
  velocity_derivative t _ :=
    ((particles A w d 0).velocity_derivative t 0).sub
      ((particles A w d 1).velocity_derivative t 0) |>.div_const 2

theorem microscopic_laws (m A w d : ℝ) :
    ∀ j, Hooke m (m*((![w+d,w-d]:Vec 2) j)^2) (particles A w d j) := by
  intro j
  exact harmonic_law _ _ _ _ _ rfl

theorem initial_alignment (A w d : ℝ) :
    (center A w d).position 0=(macroMotion A w).position 0 ∧
    (center A w d).velocity 0=(macroMotion A w).velocity 0 := by
  constructor <;> ext i <;> fin_cases i <;>
    simp [center,macroMotion,particles,MassDistribution.motion,MassDistribution.center,
      equalPair,harmonic,Fin.sum_univ_succ]

theorem center_formula (A w d t : ℝ) :
    (center A w d).position t 0=A*Real.cos (w*t)*Real.cos (d*t) := by
  simp [center,particles,MassDistribution.motion,MassDistribution.center,equalPair,harmonic,
    Fin.sum_univ_succ,add_mul,sub_mul,Real.cos_add,Real.cos_sub]
  ring

theorem hidden_formula (A w d t : ℝ) :
    hidden A w d t= -A*Real.sin (w*t)*Real.sin (d*t) := by
  simp [hidden,particles,harmonic,add_mul,sub_mul,Real.cos_add,Real.cos_sub]
  ring

theorem variance_formula (A w d t : ℝ) :
    variance (equalPair 1 (by norm_num)) (fun j => (particles A w d j).position t 0)=
      (hidden A w d t)^2 := by
  simp [variance,average,equalPair,hidden,particles,harmonic,Fin.sum_univ_succ]
  ring

theorem variance_uniform (A w d t : ℝ) :
    variance (equalPair 1 (by norm_num)) (fun j => (particles A w d j).position t 0)≤A^2 := by
  rw [variance_formula,hidden_formula]
  have hs := Real.sin_sq_le_one (w*t)
  have hd := Real.sin_sq_le_one (d*t)
  have hp : (Real.sin (w*t))^2*(Real.sin (d*t))^2≤1 :=
    (mul_le_mul hs hd (sq_nonneg _) (by norm_num)).trans (by norm_num)
  nlinarith [mul_le_mul_of_nonneg_left hp (sq_nonneg A)]

theorem extended_closure (A w d t : ℝ) :
    (center A w d).acceleration t 0=
      -(w^2+d^2)*(center A w d).position t 0-2*w*d*hidden A w d t := by
  simp [center,particles,hidden,MassDistribution.motion,MassDistribution.center,equalPair,
    harmonic,Fin.sum_univ_succ]
  ring

theorem hidden_dynamics (A w d t : ℝ) :
    (separation A w d).acceleration t 0=
      -(w^2+d^2)*hidden A w d t-2*w*d*(center A w d).position t 0 := by
  simp [separation,center,particles,hidden,MassDistribution.motion,MassDistribution.center,
    equalPair,harmonic,Fin.sum_univ_succ]
  ring

theorem omitted_force_bound (A w d t : ℝ) :
    |(center A w d).acceleration t 0+(w^2+d^2)*(center A w d).position t 0|≤
      2*|w*d*A| := by
  rw [extended_closure,hidden_formula]
  have he : -(w^2+d^2)*(center A w d).position t 0-
      2*w*d*(-A*Real.sin (w*t)*Real.sin (d*t))+
        (w^2+d^2)*(center A w d).position t 0=
          2*(w*d*A)*Real.sin (w*t)*Real.sin (d*t) := by ring
  rw [he,abs_mul,abs_mul,abs_mul,abs_of_pos (by norm_num : (0:ℝ)<2)]
  calc
    _ ≤ 2*|w*d*A| *1*1 := by gcongr <;> exact Real.abs_sin_le_one _
    _ = _ := by ring

theorem position_error (A w d t : ℝ) :
    |(center A w d).position t 0-(macroMotion A w).position t 0|≤|A| *(d*t)^2/2 := by
  rw [center_formula]
  change |A*Real.cos (w*t)*Real.cos (d*t)-(A*Real.cos (w*t)+0*Real.sin (w*t))|≤_
  have he : A*Real.cos (w*t)*Real.cos (d*t)-(A*Real.cos (w*t)+0*Real.sin (w*t))=
      A*Real.cos (w*t)*(Real.cos (d*t)-1) := by ring
  rw [he,abs_mul,abs_mul]
  have hc : |Real.cos (d*t)-1|≤(d*t)^2/2 := by
    rw [abs_of_nonpos (sub_nonpos.mpr (Real.cos_le_one _))]
    nlinarith [Real.one_sub_sq_div_two_le_cos (x := d*t)]
  calc
    _ ≤ |A| *1*((d*t)^2/2) := by
      exact mul_le_mul (mul_le_mul_of_nonneg_left (Real.abs_cos_le_one _) (abs_nonneg A)) hc
        (abs_nonneg _) (mul_nonneg (abs_nonneg _) (by norm_num))
    _ = _ := by ring

theorem horizon_interval (A w d T : ℝ) (positive : 0≤T) :
    ∀ t ∈ Set.Icc 0 T,
      |(center A w d).position t 0-(macroMotion A w).position t 0|≤|A| *d^2*T^2/2 := by
  intro t ht
  have hs : t^2≤T^2 := by nlinarith [ht.1,ht.2]
  have hb := mul_le_mul_of_nonneg_left hs (mul_nonneg (abs_nonneg A) (sq_nonneg d))
  nlinarith [position_error A w d t]

theorem velocity_formula (A w d t : ℝ) :
    (center A w d).velocity t 0=
      -A*w*Real.sin (w*t)*Real.cos (d*t)-A*d*Real.cos (w*t)*Real.sin (d*t) := by
  simp [center,particles,MassDistribution.motion,MassDistribution.center,equalPair,harmonic,
    Fin.sum_univ_succ,add_mul,sub_mul,Real.sin_add,Real.sin_sub]
  ring

theorem velocity_error (A w d t : ℝ) :
    |(center A w d).velocity t 0-(macroMotion A w).velocity t 0|≤
      |A| *(|w| *(d*t)^2/2+|d|^2*|t|) := by
  rw [velocity_formula]
  have he : -A*w*Real.sin (w*t)*Real.cos (d*t)-A*d*Real.cos (w*t)*Real.sin (d*t)-
      (macroMotion A w).velocity t 0=
      (-A*w*Real.sin (w*t))*(Real.cos (d*t)-1)+(-A*d*Real.cos (w*t))*Real.sin (d*t) := by
    simp [macroMotion,harmonic]
    ring
  rw [he]
  have hc : |Real.cos (d*t)-1|≤(d*t)^2/2 := by
    rw [abs_of_nonpos (sub_nonpos.mpr (Real.cos_le_one _))]
    nlinarith [Real.one_sub_sq_div_two_le_cos (x := d*t)]
  have h1 : |(-A*w*Real.sin (w*t))*(Real.cos (d*t)-1)|≤|A| *|w| *((d*t)^2/2) := by
    simp only [abs_mul,abs_neg]
    calc
      _ ≤ |A| *|w| *1*((d*t)^2/2) := by gcongr; exact Real.abs_sin_le_one _
      _ = _ := by ring
  have h2 : |(-A*d*Real.cos (w*t))*Real.sin (d*t)|≤|A| *|d|^2*|t| := by
    simp only [abs_mul,abs_neg]
    calc
      _ ≤ |A| *|d| *1*|d*t| := by
        exact mul_le_mul
          (mul_le_mul_of_nonneg_left (Real.abs_cos_le_one _) (mul_nonneg (abs_nonneg _) (abs_nonneg _)))
          (Real.abs_sin_le_abs) (abs_nonneg _)
          (mul_nonneg (mul_nonneg (abs_nonneg _) (abs_nonneg _)) (by norm_num))
      _ = _ := by rw [abs_mul]; ring
  calc
    _ ≤ |(-A*w*Real.sin (w*t))*(Real.cos (d*t)-1)|+
        |(-A*d*Real.cos (w*t))*Real.sin (d*t)| := abs_add_le _ _
    _ ≤ _ := by nlinarith [h1,h2]

theorem unresolved_frequency_changes_acceleration :
    (center 1 1 0).position 0=(center 1 1 1).position 0 ∧
    (center 1 1 0).velocity 0=(center 1 1 1).velocity 0 ∧
    (center 1 1 0).acceleration 0 ≠ (center 1 1 1).acceleration 0 := by
  refine ⟨?_,?_,?_⟩
  · exact (initial_alignment 1 1 0).1.trans (initial_alignment 1 1 1).1.symm
  · exact (initial_alignment 1 1 0).2.trans (initial_alignment 1 1 1).2.symm
  · intro h
    have hh := congrFun h 0
    norm_num [center,particles,MassDistribution.motion,MassDistribution.center,equalPair,
      harmonic,Fin.sum_univ_succ] at hh

theorem exact_limit (A w t : ℝ) :
    (center A w 0).position t=(macroMotion A w).position t ∧
      variance (equalPair 1 (by norm_num)) (fun j => (particles A w 0 j).position t 0)=0 := by
  constructor
  · ext i
    fin_cases i
    simp [center_formula,macroMotion,harmonic]
  · rw [variance_formula,hidden_formula]
    simp

end
end PhysHorizon.MomentDynamics
