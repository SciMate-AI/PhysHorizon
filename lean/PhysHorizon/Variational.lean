module

public import PhysHorizon.Lagrangian
public import Mathlib.Analysis.Calculus.ParametricIntegral
public import Mathlib.Analysis.Calculus.Deriv.Support
public import Mathlib.Analysis.Distribution.AEEqOfIntegralContDiff
public import Mathlib.MeasureTheory.Measure.OpenPos

/-! Genuine action and first variation for a general time-dependent Jet.
Differentiating under the integral has explicit measurable domination
obligations. They concern the integrand, not the desired action derivative.
Euler--Lagrange implies stationarity for every admissible variation.
The converse uses all compactly supported coordinate variations and the
fundamental lemma, with genuine momentum derivatives and domination. -/

@[expose] public section
namespace PhysHorizon.Variational
noncomputable section
open PhysHorizon.Newton PhysHorizon.Lagrangian MeasureTheory intervalIntegral Finset
open scoped Topology ContDiff

def perturbed {n} (q : Motion n) (η dη : ℝ → Vec n) (ε t : ℝ) : State n :=
  (t,(q.position t+ε • η t,q.velocity t+ε • dη t))

def integrand {n} (L : Jet n) (q : Motion n) (η dη : ℝ → Vec n) (ε t : ℝ) :=
  L.value (perturbed q η dη ε t)

def variationIntegrand {n} (L : Jet n) (q : Motion n) (η dη : ℝ → Vec n) (ε t : ℝ) :=
  (∑ i, L.dq (perturbed q η dη ε t) i*η t i)+
  ∑ i, L.dv (perturbed q η dη ε t) i*dη t i

def action {n} (L : Jet n) (q : Motion n) (η dη : ℝ → Vec n) (a b ε : ℝ) :=
  ∫ t in Set.Icc a b, integrand L q η dη ε t

def firstVariation {n} (L : Jet n) (q : Motion n) (η dη : ℝ → Vec n) (a b : ℝ) :=
  ∫ t in Set.Icc a b, variationIntegrand L q η dη 0 t

theorem integrand_derivative {n} (L : Jet n) (q : Motion n) (η dη : ℝ → Vec n) (ε t : ℝ) :
    HasDerivAt (fun e => integrand L q η dη e t) (variationIntegrand L q η dη ε t) ε := by
  have hq := hasDerivAt_pi.mpr (fun i : Fin n =>
    ((hasDerivAt_id ε).mul_const (η t i)).const_add (q.position t i))
  have hv := hasDerivAt_pi.mpr (fun i : Fin n =>
    ((hasDerivAt_id ε).mul_const (dη t i)).const_add (q.velocity t i))
  have hp : HasDerivAt (fun e => perturbed q η dη e t) (0,(η t,dη t)) ε := by
    convert (hasDerivAt_const ε t).prodMk (hq.prodMk hv) using 1
    · funext e
      apply Prod.ext rfl
      apply Prod.ext <;> ext i <;> rfl
    · simp
  convert (L.derivative (perturbed q η dη ε t)).comp_hasDerivAt ε hp using 1
  · rfl
  · simp only [differential_apply,mul_zero,zero_add,variationIntegrand]

structure Domination {n} (L : Jet n) (q : Motion n) (η dη : ℝ → Vec n) (a b : ℝ) where
  neighborhood : Set ℝ
  at_zero : neighborhood ∈ 𝓝 (0:ℝ)
  bound : ℝ → ℝ
  measurable : ∀ᶠ ε in 𝓝 (0:ℝ), AEStronglyMeasurable (integrand L q η dη ε)
    (volume.restrict (Set.Icc a b))
  initial_integrable : Integrable (integrand L q η dη 0) (volume.restrict (Set.Icc a b))
  derivative_measurable : AEStronglyMeasurable (variationIntegrand L q η dη 0)
    (volume.restrict (Set.Icc a b))
  derivative_bound : ∀ᵐ t ∂volume.restrict (Set.Icc a b), ∀ ε ∈ neighborhood,
    ‖variationIntegrand L q η dη ε t‖≤bound t
  bound_integrable : Integrable bound (volume.restrict (Set.Icc a b))

theorem action_derivative {n} (L : Jet n) (q : Motion n) (η dη : ℝ → Vec n) (a b : ℝ)
    (regularity : Domination L q η dη a b) :
    HasDerivAt (action L q η dη a b) (firstVariation L q η dη a b) 0 := by
  exact (hasDerivAt_integral_of_dominated_loc_of_deriv_le regularity.at_zero
    regularity.measurable regularity.initial_integrable regularity.derivative_measurable
    regularity.derivative_bound regularity.bound_integrable
    (Filter.Eventually.of_forall (fun t ε _ => integrand_derivative L q η dη ε t))).2

theorem first_variation_stationary {n} (L : Jet n) (q : Motion n) (η dη : ℝ → Vec n)
    (a b : ℝ) (hab : a≤b) (law : EulerLagrangeOn L q (Set.Icc a b))
    (hη : ∀ t i, HasDerivAt (fun s => η s i) (dη t i) t)
    (hcη : ∀ i, Continuous (fun t => dη t i))
    (hcq : ∀ i, Continuous (fun t => L.dq (state q t) i))
    (hcp : ∀ i, Continuous (fun t => p L q t i))
    (endpoints : η a=0 ∧ η b=0) : firstVariation L q η dη a b=0 := by
  have heta (i : Fin n) : Continuous (fun t => η t i) :=
    continuous_iff_continuousAt.mpr (fun t => (hη t i).continuousAt)
  have hi (i : Fin n) : ∫ t in a..b,
      (L.dq (state q t) i*η t i+p L q t i*dη t i)=0 := by
    have hh := integral_deriv_mul_eq_sub_of_hasDerivAt (hcp i).continuousOn (heta i).continuousOn
      (fun t ht => law t (by
        have hu : t ∈ Set.Ioo a b := by simpa [min_eq_left hab,max_eq_right hab] using ht
        exact ⟨hu.1.le,hu.2.le⟩) i)
      (fun t _ => hη t i) ((hcq i).intervalIntegrable a b) ((hcη i).intervalIntegrable a b)
    simpa [endpoints.1,endpoints.2,Pi.mul_apply] using hh
  unfold firstVariation
  have hh : variationIntegrand L q η dη 0=(fun t => ∑ i,
      (L.dq (state q t) i*η t i+p L q t i*dη t i)) := by
    funext t
    simp [variationIntegrand,perturbed,state,p,Finset.sum_add_distrib]
  rw [hh,MeasureTheory.integral_finsetSum]
  · apply Finset.sum_eq_zero
    intro i _
    rw [MeasureTheory.integral_Icc_eq_integral_Ioc,← integral_of_le hab]
    exact hi i
  · intro i _
    exact (((hcq i).mul (heta i)).add ((hcp i).mul (hcη i))).integrableOn_Icc

theorem hamilton_stationary {n} (L : Jet n) (q : Motion n) (η dη : ℝ → Vec n)
    (a b : ℝ) (hab : a≤b) (regularity : Domination L q η dη a b)
    (law : EulerLagrangeOn L q (Set.Icc a b))
    (hη : ∀ t i, HasDerivAt (fun s => η s i) (dη t i) t)
    (hcη : ∀ i, Continuous (fun t => dη t i))
    (hcq : ∀ i, Continuous (fun t => L.dq (state q t) i))
    (hcp : ∀ i, Continuous (fun t => p L q t i))
    (endpoints : η a=0 ∧ η b=0) : HasDerivAt (action L q η dη a b) 0 0 := by
  simpa only [first_variation_stationary L q η dη a b hab law hη hcη hcq hcp endpoints]
    using action_derivative L q η dη a b regularity

/-- The fundamental lemma upgrades the distributional conclusion to pointwise
equality by continuity. The hypothesis quantifies over every smooth test. -/
theorem fundamental_lemma (f : ℝ → ℝ) (U : Set ℝ) (hU : IsOpen U)
    (hf : ContinuousOn f U)
    (tests : ∀ g : ℝ → ℝ, ContDiff ℝ ∞ g → HasCompactSupport g →
      tsupport g ⊆ U → (∫ t, g t*f t)=0) : ∀ t ∈ U, f t=0 := by
  have ha := hU.ae_eq_zero_of_integral_contDiff_smul_eq_zero
    (μ := volume) (hf.locallyIntegrableOn hU.measurableSet) (by simpa using tests)
  have he : f =ᵐ[volume.restrict U] (fun _ => 0) := by
    change ∀ᵐ t ∂volume.restrict U, f t=0
    rw [ae_restrict_iff' hU.measurableSet]
    exact ha
  exact Measure.eqOn_open_of_ae_eq he hU hf continuousOn_const

def coordinateVariation {n} (i : Fin n) (g : ℝ → ℝ) (t : ℝ) : Vec n :=
  Pi.single i (g t)

def CompactStationary {n} (L : Jet n) (q : Motion n) (a b : ℝ) : Prop :=
  ∀ (i : Fin n) (g : ℝ → ℝ), ContDiff ℝ ∞ g → HasCompactSupport g →
    tsupport g ⊆ Set.Ioo a b → HasDerivAt
      (action L q (coordinateVariation i g) (coordinateVariation i (deriv g)) a b) 0 0

theorem coordinate_first_variation {n} (L : Jet n) (q : Motion n)
    (i : Fin n) (g : ℝ → ℝ) (a b : ℝ) :
    firstVariation L q (coordinateVariation i g) (coordinateVariation i (deriv g)) a b=
      ∫ t in Set.Icc a b, (L.dq (state q t) i*g t+p L q t i*deriv g t) := by
  unfold firstVariation
  congr 1
  funext t
  simp [variationIntegrand,perturbed,coordinateVariation,state,p,Pi.single_apply]

/-- Necessity in Hamilton's principle. Momentum regularity supplies its actual
derivative dp, not the Euler--Lagrange equation. Stationarity plus all compact
coordinate variations derives that equation on the open time interval. -/
theorem stationary_euler_lagrange {n} (L : Jet n) (q : Motion n) (dp : ℝ → Vec n)
    (a b : ℝ) (hab : a<b)
    (hpd : ∀ t i, HasDerivAt (fun s => p L q s i) (dp t i) t)
    (hcpd : ∀ i, Continuous (fun t => dp t i))
    (hcq : ∀ i, Continuous (fun t => L.dq (state q t) i))
    (dominated : ∀ (i : Fin n) (g : ℝ → ℝ), ContDiff ℝ ∞ g → HasCompactSupport g →
      tsupport g ⊆ Set.Ioo a b →
      Domination L q (coordinateVariation i g) (coordinateVariation i (deriv g)) a b)
    (stationary : CompactStationary L q a b) : EulerLagrangeOn L q (Set.Ioo a b) := by
  have residual (i : Fin n) : ∀ t ∈ Set.Ioo a b, L.dq (state q t) i-dp t i=0 := by
    apply fundamental_lemma _ _ isOpen_Ioo ((hcq i).sub (hcpd i)).continuousOn
    intro g hg hgc hgs
    have hdg : Continuous (deriv g) := hg.continuous_deriv (by simp)
    have hgd (t : ℝ) : HasDerivAt g (deriv g t) t :=
      (hg.differentiable (by simp)).differentiableAt.hasDerivAt
    have hcp : Continuous (fun t => p L q t i) :=
      continuous_iff_continuousAt.mpr (fun t => (hpd t i).continuousAt)
    have end0 (t : ℝ) (ht : t ∉ Set.Ioo a b) : g t=0 := by
      apply image_eq_zero_of_notMem_tsupport
      exact fun h => ht (hgs h)
    have hi := integral_deriv_mul_eq_sub_of_hasDerivAt hcp.continuousOn hg.continuous.continuousOn
      (fun t _ => hpd t i) (fun t _ => hgd t)
      ((hcpd i).intervalIntegrable a b) (hdg.intervalIntegrable a b)
    have hib : ∫ t in Set.Icc a b, (dp t i*g t+p L q t i*deriv g t)=0 := by
      rw [MeasureTheory.integral_Icc_eq_integral_Ioc,← integral_of_le hab.le]
      simpa [end0 a (by simp),end0 b (by simp),Pi.mul_apply] using hi
    have hv := (action_derivative L q _ _ a b (dominated i g hg hgc hgs)).unique
      (stationary i g hg hgc hgs)
    rw [coordinate_first_variation] at hv
    have he : ∫ t in Set.Icc a b, g t*(L.dq (state q t) i-dp t i)=0 := by
      have hs := integral_sub (μ := volume.restrict (Set.Icc a b))
        ((((hcq i).mul hg.continuous).add (hcp.mul hdg)).integrableOn_Icc)
        ((((hcpd i).mul hg.continuous).add (hcp.mul hdg)).integrableOn_Icc)
      have hh : (fun t => (L.dq (state q t) i*g t+p L q t i*deriv g t)-
          (dp t i*g t+p L q t i*deriv g t))=
          (fun t => g t*(L.dq (state q t) i-dp t i)) := by funext t; ring
      have hs' : (∫ t in Set.Icc a b,
          (L.dq (state q t) i*g t+p L q t i*deriv g t)-
          (dp t i*g t+p L q t i*deriv g t))=
          (∫ t in Set.Icc a b, L.dq (state q t) i*g t+p L q t i*deriv g t)-
          (∫ t in Set.Icc a b, dp t i*g t+p L q t i*deriv g t) := hs
      rw [hh,hv,hib,sub_self] at hs'
      exact hs'
    rw [setIntegral_eq_integral_of_forall_compl_eq_zero] at he
    · exact he
    · intro t ht
      rw [end0 t (fun h => ht ⟨h.1.le,h.2.le⟩),zero_mul]
  intro t ht i
  have he := residual i t ht
  convert hpd t i using 1
  exact sub_eq_zero.mp he

end
end PhysHorizon.Variational
