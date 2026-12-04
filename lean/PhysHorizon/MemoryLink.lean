module

public import PhysHorizon.MomentDynamics
public import Mathlib.MeasureTheory.Integral.IntervalIntegral.FundThmCalculus

/-! Exact elimination of a hidden oscillator produces a memory integral.
The input is a pair of actual second-order motions satisfying their coupled
laws. The projected motion is not assumed to solve a Markovian closure. -/
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.MemoryLink
noncomputable section
open PhysHorizon.Newton PhysHorizon.CoarseGraining PhysHorizon.Bodies
open MeasureTheory intervalIntegral

def convolution (w : ℝ) (x : Motion 1) (t : ℝ) :=
  ∫ s in (0:ℝ)..t, Real.sin (w*(t-s))/w*x.position s 0
def freeHidden (w : ℝ) (y : Motion 1) (t : ℝ) :=
  y.position 0 0*Real.cos (w*t)+y.velocity 0 0/w*Real.sin (w*t)

theorem forced_representation (w : ℝ) (hw : w≠0) (y : Motion 1)
    (f : ℝ → ℝ) (continuous : Continuous f)
    (law : ∀ s, y.acceleration s 0+w^2*y.position s 0=f s) (t : ℝ) :
    y.position t 0=freeHidden w y t+
      ∫ s in (0:ℝ)..t, Real.sin (w*(t-s))/w*f s := by
  let W (s : ℝ) := y.velocity s 0*Real.sin (w*(t-s))/w+
    y.position s 0*Real.cos (w*(t-s))
  have hd (s : ℝ) : HasDerivAt W (Real.sin (w*(t-s))/w*f s) s := by
    have hh := ((((hasDerivAt_id s).const_sub t).const_mul w))
    convert (((y.velocity_derivative s 0).mul hh.sin).div_const w).add
      ((y.position_derivative s 0).mul hh.cos) using 1
    · rfl
    · simp only [id_eq]
      field_simp [hw]
      linear_combination -Real.sin (w*(t-s))*law s
  have hc : Continuous (fun s => Real.sin (w*(t-s))/w*f s) := by fun_prop
  have he := integral_eq_sub_of_hasDerivAt (fun s _ => hd s) (hc.intervalIntegrable 0 t)
  dsimp [W] at he
  simp only [sub_self,mul_zero,Real.sin_zero,Real.cos_zero,mul_one,zero_div,mul_zero,
    zero_add,sub_zero] at he
  dsimp [freeHidden]
  linear_combination -he

theorem hidden_elimination (w coupling : ℝ) (hw : w≠0) (x y : Motion 1)
    (law : ∀ t, y.acceleration t 0= -w^2*y.position t 0-coupling*x.position t 0)
    (t : ℝ) :
    y.position t 0=freeHidden w y t-coupling*convolution w x t := by
  have hc : Continuous (fun s => -coupling*x.position s 0) :=
    continuous_const.mul (continuous_iff_continuousAt.mpr (fun s => (x.position_derivative s 0).continuousAt))
  have he := forced_representation w hw y _ hc
    (fun s => by rw [law s]; ring) t
  rw [show (fun s => Real.sin (w*(t-s))/w*(-coupling*x.position s 0))=
      (fun s => (-coupling)*(Real.sin (w*(t-s))/w*x.position s 0)) by funext s; ring,
    intervalIntegral.integral_const_mul] at he
  simpa only [convolution,neg_mul,sub_eq_add_neg] using he

theorem exact_memory_equation (w coupling : ℝ) (hw : w≠0) (x y : Motion 1)
    (retained : ∀ t, x.acceleration t 0= -w^2*x.position t 0-coupling*y.position t 0)
    (hidden : ∀ t, y.acceleration t 0= -w^2*y.position t 0-coupling*x.position t 0) :
    ∀ t, x.acceleration t 0= -w^2*x.position t 0-
      coupling*freeHidden w y t+coupling^2*convolution w x t := by
  intro t
  rw [retained t,hidden_elimination w coupling hw x y hidden t]
  ring

theorem particle_projection_memory (A w d : ℝ) (positive : 0<w^2+d^2) :
    ∀ t, (PhysHorizon.MomentDynamics.center A w d).acceleration t 0=
      -(w^2+d^2)*(PhysHorizon.MomentDynamics.center A w d).position t 0-
      (2*w*d)*freeHidden (Real.sqrt (w^2+d^2)) (PhysHorizon.MomentDynamics.separation A w d) t+
      (2*w*d)^2*convolution (Real.sqrt (w^2+d^2)) (PhysHorizon.MomentDynamics.center A w d) t := by
  have hs := Real.sq_sqrt positive.le
  have h := exact_memory_equation (Real.sqrt (w^2+d^2)) (2*w*d)
    (Real.sqrt_pos.mpr positive).ne'
    (PhysHorizon.MomentDynamics.center A w d) (PhysHorizon.MomentDynamics.separation A w d)
    (fun t => by simpa only [hs,PhysHorizon.MomentDynamics.separation] using PhysHorizon.MomentDynamics.extended_closure A w d t)
    (fun t => by simpa only [hs,PhysHorizon.MomentDynamics.separation] using PhysHorizon.MomentDynamics.hidden_dynamics A w d t)
  simpa only [hs] using h

/-- A caller-provided state enclosure yields a uniform bound on the entire
memory integral. No numerical tolerance is fixed by the theory. -/
theorem memory_bound (w B T : ℝ) (hw : w≠0) (x : Motion 1)
    (positive : 0≤T) (bound : ∀ s∈Set.Icc 0 T, |x.position s 0|≤B) :
    |convolution w x T|≤B*T/|w| := by
  have hb := bound 0 ⟨le_rfl,positive⟩
  have hn : 0≤B := (abs_nonneg _).trans hb
  have hi := intervalIntegral.norm_integral_le_of_norm_le_const
    (a := (0:ℝ)) (b := T) (C := B/|w|)
    (f := fun s => Real.sin (w*(T-s))/w*x.position s 0) (fun s hs => by
      have hx := bound s ⟨(Set.uIoc_of_le positive ▸ hs).1.le,(Set.uIoc_of_le positive ▸ hs).2⟩
      simp only [Real.norm_eq_abs,abs_mul,abs_div]
      calc
        |Real.sin (w*(T-s))| / |w| * |x.position s 0|≤(1/|w|)*B :=
          mul_le_mul (div_le_div_of_nonneg_right (Real.abs_sin_le_one _) (abs_nonneg _)) hx
            (abs_nonneg _) (by positivity)
        _=B/|w| := by ring)
  simpa only [Real.norm_eq_abs,convolution,sub_zero,abs_of_nonneg positive,
    div_mul_eq_mul_div] using hi

/-- Higher-order closure requires skewness as well as variance. -/
def thirdMoment {k : ℕ} (d : MassDistribution 1 k) (x : Fin k → ℝ) :=
  average d (fun j => (x j-average d x)^3)

theorem centered_average {k : ℕ} (d : MassDistribution 1 k) (x : Fin k → ℝ) :
    average d (fun j => x j-average d x)=0 := by
  have he : (fun j => x j-average d x)=(fun j => x j+(-average d x)) := by rfl
  rw [he,average_add,average_constant]
  ring

theorem third_moment_identity {k : ℕ} (d : MassDistribution 1 k) (x : Fin k → ℝ) :
    average d (fun j => (x j)^3)=
      (average d x)^3+3*average d x*variance d x+thirdMoment d x := by
  have he : (fun j => (x j-average d x)^3)=
      (fun j => ((x j)^3+(-3*average d x)*(x j)^2)+
        (3*(average d x)^2*x j+(-(average d x)^3))) := by funext j; ring
  dsimp [thirdMoment]
  rw [he,average_add,average_add,average_add,average_scale,average_scale,average_constant,
    variance_identity]
  ring

theorem cubic_closure {k : ℕ} (d : MassDistribution 1 k) (a b c e : ℝ) (x : Fin k → ℝ) :
    average d (fun j => a+b*x j+c*(x j)^2+e*(x j)^3)-
      (a+b*average d x+c*(average d x)^2+e*(average d x)^3)=
        (c+3*e*average d x)*variance d x+e*thirdMoment d x := by
  rw [average_add,average_scale,third_moment_identity]
  have hh := quadratic_closure d a b c x
  nlinarith

def equalTriple : MassDistribution 1 3 where
  mass _ := 1
  positive _ := by norm_num
  total := 3
  total_eq := by norm_num [Fin.sum_univ_succ]
  total_positive := by norm_num

theorem equal_variance_different_skewness :
    average equalTriple (![1,1,-2])=average equalTriple (![-1,-1,2]) ∧
    variance equalTriple (![1,1,-2])=variance equalTriple (![-1,-1,2]) ∧
    thirdMoment equalTriple (![1,1,-2])≠thirdMoment equalTriple (![-1,-1,2]) := by
  norm_num [CoarseGraining.average,variance,thirdMoment,equalTriple,Fin.sum_univ_succ]

end
end PhysHorizon.MemoryLink
