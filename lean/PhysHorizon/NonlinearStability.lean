module

public import PhysHorizon.Bifurcation
public import Mathlib.Analysis.Calculus.Deriv.MeanValue
public import Mathlib.Analysis.SpecialFunctions.ExpDeriv

/-! Nonlinear energy inequalities, with an actual integrating factor.
Exponential decay and a nonlinear Hopf normal form are separate statements;
neither conclusion follows solely from a linearized eigenvalue label. -/
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.NonlinearStability
noncomputable section
open Filter
open scoped Topology

theorem exponential_energy_bound (V dV : ℝ → ℝ) (rate a b : ℝ)
    (derivative : ∀ t ∈ Set.Icc a b, HasDerivAt V (dV t) t)
    (dissipation : ∀ t ∈ Set.Icc a b, dV t≤ -rate*V t) :
    ∀ t ∈ Set.Icc a b, V t≤V a*Real.exp (-rate*(t-a)) := by
  let W (t : ℝ) := Real.exp (rate*(t-a))*V t
  have hd (t : ℝ) (ht : t∈Set.Icc a b) : HasDerivAt W
      (Real.exp (rate*(t-a))*(rate*V t+dV t)) t := by
    convert ((((hasDerivAt_id t).sub_const a).const_mul rate).exp.mul (derivative t ht)) using 1
    · rfl
    · simp only [id_eq]; ring
  have hm : AntitoneOn W (Set.Icc a b) :=
    antitoneOn_of_hasDerivWithinAt_nonpos (convex_Icc a b)
      (fun t ht => (hd t ht).continuousAt.continuousWithinAt)
      (fun t ht => (hd t (interior_subset ht)).hasDerivWithinAt)
      (fun t ht => mul_nonpos_of_nonneg_of_nonpos (Real.exp_pos _).le
        (by linarith [dissipation t (interior_subset ht)]))
  intro t ht
  have h := hm (show a∈Set.Icc a b from ⟨le_rfl,ht.1.trans ht.2⟩) ht ht.1
  have hp := mul_le_mul_of_nonneg_left h (Real.exp_pos (-rate*(t-a))).le
  dsimp [W] at hp
  have he : Real.exp (-rate*(t-a))*Real.exp (rate*(t-a))=1 := by
    rw [← Real.exp_add]; ring_nf; exact Real.exp_zero
  have hl : Real.exp (-rate*(t-a))*(Real.exp (rate*(t-a))*V t)=V t := by
    rw [← mul_assoc,he,one_mul]
  rw [hl] at hp
  simpa only [sub_self,mul_zero,Real.exp_zero,one_mul,mul_one,mul_comm] using hp

theorem pitchfork_nonlinear_decay (mu : ℝ) (x : ℝ → ℝ) (a b : ℝ)
    (law : ∀ t∈Set.Icc a b, HasDerivAt x (PhysHorizon.Bifurcation.pitchfork mu (x t)) t) :
    ∀ t∈Set.Icc a b, (x t)^2≤(x a)^2*Real.exp (2*mu*(t-a)) := by
  have h := exponential_energy_bound (fun t => (x t)^2)
    (fun t => 2*x t*PhysHorizon.Bifurcation.pitchfork mu (x t)) (-2*mu) a b
    (fun t ht => by convert (law t ht).pow 2 using 1 <;> ring)
    (fun t _ => by
      dsimp [PhysHorizon.Bifurcation.pitchfork]
      nlinarith [sq_nonneg ((x t)^2)])
  simpa using h

theorem pitchfork_asymptotic (mu : ℝ) (negative : mu<0) (x : ℝ → ℝ)
    (law : ∀ t, HasDerivAt x (PhysHorizon.Bifurcation.pitchfork mu (x t)) t) :
    Tendsto (fun t => (x t)^2) atTop (𝓝 0) := by
  have h := Real.tendsto_exp_atBot.comp
    (tendsto_id.const_mul_atTop_of_neg (by linarith : 2*mu<0))
  have hb : Tendsto (fun t : ℝ => (x 0)^2*Real.exp (2*mu*t)) atTop (𝓝 0) := by
    simpa using h.const_mul ((x 0)^2)
  apply squeeze_zero' (Eventually.of_forall (fun t => sq_nonneg (x t))) _ hb
  filter_upwards [eventually_ge_atTop (0:ℝ)] with t ht
  simpa only [sub_zero] using pitchfork_nonlinear_decay mu x 0 t (fun s _ => law s) t ⟨ht,le_rfl⟩

def hopf (mu w : ℝ) (z : ℝ × ℝ) : ℝ × ℝ :=
  ((mu-(z.1^2+z.2^2))*z.1-w*z.2,w*z.1+(mu-(z.1^2+z.2^2))*z.2)
def radiusSquared (z : ℝ × ℝ) := z.1^2+z.2^2

theorem radial_equation (mu w : ℝ) (z : ℝ → ℝ × ℝ) (t : ℝ)
    (law : HasDerivAt z (hopf mu w (z t)) t) :
    HasDerivAt (fun s => radiusSquared (z s))
      (2*radiusSquared (z t)*(mu-radiusSquared (z t))) t := by
  have hx : HasDerivAt (fun s => (z s).1) (hopf mu w (z t)).1 t :=
    (ContinuousLinearMap.fst ℝ ℝ ℝ).hasFDerivAt.comp_hasDerivAt t law
  have hy : HasDerivAt (fun s => (z s).2) (hopf mu w (z t)).2 t :=
    (ContinuousLinearMap.snd ℝ ℝ ℝ).hasFDerivAt.comp_hasDerivAt t law
  convert (hx.pow 2).add (hy.pow 2) using 1
  · rfl
  · dsimp [hopf,radiusSquared]; ring

def orbit (r w phase t : ℝ) := (r*Real.cos (w*t+phase),r*Real.sin (w*t+phase))

theorem orbit_radius (r w phase t : ℝ) : radiusSquared (orbit r w phase t)=r^2 := by
  dsimp [radiusSquared,orbit]
  nlinarith [Real.sin_sq_add_cos_sq (w*t+phase)]

theorem hopf_periodic_solution (r w phase : ℝ) (t : ℝ) :
    HasDerivAt (orbit r w phase) (hopf (r^2) w (orbit r w phase t)) t := by
  have hh := ((((hasDerivAt_id t).const_mul w).add_const phase).cos.const_mul r).prodMk
    ((((hasDerivAt_id t).const_mul w).add_const phase).sin.const_mul r)
  convert hh using 1
  · rfl
  · have he := orbit_radius r w phase t
    dsimp [radiusSquared] at he
    simp only [hopf,he,sub_self,zero_mul,zero_add,add_zero]
    apply Prod.ext <;> dsimp [orbit] <;> ring

theorem orbit_period (r w phase : ℝ) (hw : w≠0) (t : ℝ) :
    orbit r w phase (t+2*Real.pi/w)=orbit r w phase t := by
  have he : w*(t+2*Real.pi/w)+phase=(w*t+phase)+2*Real.pi := by field_simp; ring
  simp only [orbit,he,Real.cos_add_two_pi,Real.sin_add_two_pi]

/-- The squared radial deviation is a nonlinear Lyapunov function. On a
positive annulus it has a derived strict exponential rate. -/
theorem radial_attraction (mu w lower a b : ℝ) (z : ℝ → ℝ × ℝ)
    (law : ∀ t∈Set.Icc a b, HasDerivAt z (hopf mu w (z t)) t)
    (annulus : ∀ t∈Set.Icc a b, lower≤radiusSquared (z t)) :
    ∀ t∈Set.Icc a b,
      (radiusSquared (z t)-mu)^2≤(radiusSquared (z a)-mu)^2*
        Real.exp (-4*lower*(t-a)) := by
  have h := exponential_energy_bound
    (fun t => (radiusSquared (z t)-mu)^2)
    (fun t => -4*radiusSquared (z t)*(radiusSquared (z t)-mu)^2) (4*lower) a b
    (fun t ht => by
      convert ((radial_equation mu w z t (law t ht)).sub_const mu).pow 2 using 1 <;> ring)
    (fun t ht => by
      nlinarith [mul_nonneg (sub_nonneg.mpr (annulus t ht)) (sq_nonneg (radiusSquared (z t)-mu))])
  simpa only [neg_mul] using h

end
end PhysHorizon.NonlinearStability
