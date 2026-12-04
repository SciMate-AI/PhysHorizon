module

public import Mathlib.Analysis.Distribution.SchwartzSpace.Deriv
public import Mathlib.Analysis.Calculus.FDeriv.Symmetric
public import Mathlib.MeasureTheory.Function.L2Space
public import Mathlib.Tactic
/-! Korn identity and a quantitative Lame-energy lower bound on Schwartz
vector displacements in any finite dimension, obtained from genuine mixed
derivatives and whole-space integration by parts. No assumed Korn estimate,
coercivity or weak-solution existence is used. The identity extends to the actual L2 closure of smooth gradients.
Boundary traces and Poincare estimates remain separate obligations. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
@[expose] public section
namespace PhysHorizon.Korn
noncomputable section
open MeasureTheory SchwartzMap LineDeriv
open scoped LineDeriv
variable {n : ℕ}
abbrev Space (n : ℕ) := Fin n → ℝ
abbrev Displacement (n : ℕ) := Fin n → 𝓢(Space n, ℝ)
def gradientComponent (j : Fin n) (f : 𝓢(Space n,ℝ)) : 𝓢(Space n,ℝ) :=
  ∂_{(Pi.single j (1:ℝ) : Space n)} f

theorem partial_commute (i j : Fin n) (f : 𝓢(Space n,ℝ)) :
    gradientComponent i (gradientComponent j f)=gradientComponent j (gradientComponent i f) := by
  ext x
  have hd : DifferentiableAt ℝ (fderiv ℝ f) x :=
    (SchwartzMap.fderivCLM ℝ (Space n) ℝ f).differentiableAt
  change (fderiv ℝ (fun y => fderiv ℝ f y (Pi.single j (1:ℝ))) x)
      (Pi.single i (1:ℝ)) =
    (fderiv ℝ (fun y => fderiv ℝ f y (Pi.single i (1:ℝ))) x)
      (Pi.single j (1:ℝ))
  simp only [fderiv_clm_apply hd (differentiableAt_const _)]
  simp
  exact ((f.smooth ⊤).contDiffAt.isSymmSndFDerivAt (by norm_num)) _ _

theorem cross_integral (u : Displacement n) (i j : Fin n) :
    (∫ x, gradientComponent j (u i) x * gradientComponent i (u j) x)=
    ∫ x, gradientComponent i (u i) x * gradientComponent j (u j) x := by
  rw [show (∫ x, gradientComponent j (u i) x * gradientComponent i (u j) x)=
      -(∫ x, u i x * gradientComponent j (gradientComponent i (u j)) x) by
        symm
        rw [gradientComponent]
        rw [SchwartzMap.integral_mul_lineDerivOp_right_eq_neg_left]
        simp [gradientComponent]]
  rw [partial_commute j i]
  rw [gradientComponent,SchwartzMap.integral_mul_lineDerivOp_right_eq_neg_left]
  simp [gradientComponent]


def product (f g : 𝓢(Space n,ℝ)) : 𝓢(Space n,ℝ) :=
  SchwartzMap.pairing (ContinuousLinearMap.mul ℝ ℝ) f g
@[simp] theorem product_apply (f g : 𝓢(Space n,ℝ)) (x : Space n) :
    product f g x=f x*g x := rfl

def symmetricGradient (u : Displacement n) (i j : Fin n) : 𝓢(Space n,ℝ) :=
  (1/2:ℝ) • (gradientComponent j (u i)+gradientComponent i (u j))
def divergence (u : Displacement n) : 𝓢(Space n,ℝ) := ∑ i, gradientComponent i (u i)
def gradientEnergy (u : Displacement n) := ∑ i, ∑ j, ∫ x, (gradientComponent j (u i) x)^2
def strainEnergy (u : Displacement n) := ∑ i, ∑ j, ∫ x, (symmetricGradient u i j x)^2
def divergenceEnergy (u : Displacement n) := ∫ x, (divergence u x)^2

private theorem component_identity (f g : 𝓢(Space n,ℝ)) :
    2*(∫ x, (((1/2:ℝ) • (f+g)) x)^2)=
      (∫ x, (f x)^2)/2+(∫ x, (g x)^2)/2+(∫ x, f x*g x) := by
  have hf : Integrable (fun x => (f x)^2) := by simpa only [pow_two,product,SchwartzMap.pairing_apply,ContinuousLinearMap.mul_apply'] using (product f f).integrable (μ := volume)
  have hg : Integrable (fun x => (g x)^2) := by simpa only [pow_two,product,SchwartzMap.pairing_apply,ContinuousLinearMap.mul_apply'] using (product g g).integrable (μ := volume)
  have hfg : Integrable (fun x => f x*g x) := (product f g).integrable (μ := volume)
  have he : (fun x => (((1/2:ℝ) • (f+g)) x)^2)=
      fun x => ((f x)^2/2+(g x)^2/2+f x*g x)/2 := by
    funext x; simp; ring
  rw [he,integral_div,integral_add (by fun_prop) hfg,
    integral_add (hf.div_const 2) (hg.div_const 2),integral_div,integral_div]
  ring

theorem divergence_energy (u : Displacement n) :
    divergenceEnergy u=∑ i, ∑ j, ∫ x, gradientComponent i (u i) x*gradientComponent j (u j) x := by
  unfold divergenceEnergy divergence
  simp only [sum_apply,pow_two,Finset.sum_mul,Finset.mul_sum]
  rw [integral_finsetSum]
  · congr 1; funext i
    simpa only [mul_comm,product,SchwartzMap.pairing_apply,ContinuousLinearMap.mul_apply'] using
      integral_finsetSum Finset.univ (fun j _ => (product (gradientComponent j (u j)) (gradientComponent i (u i))).integrable (μ := volume))
  · intro i _
    exact integrable_finsetSum _ (fun j _ => (product (gradientComponent j (u j)) (gradientComponent i (u i))).integrable (μ := volume))

theorem korn_identity (u : Displacement n) :
    2*strainEnergy u=gradientEnergy u+divergenceEnergy u := by
  unfold strainEnergy
  simp_rw [Finset.mul_sum,show ∀ i j, 2*(∫ x, (symmetricGradient u i j x)^2)=
      (∫ x, (gradientComponent j (u i) x)^2)/2+
      (∫ x, (gradientComponent i (u j) x)^2)/2+
      (∫ x, gradientComponent j (u i) x*gradientComponent i (u j) x) from
    fun i j => component_identity _ _]
  simp_rw [cross_integral,Finset.sum_add_distrib]
  rw [← divergence_energy]
  have he : (∑ i, ∑ j, (∫ x, (gradientComponent i (u j) x)^2)/2)=
      ∑ i, ∑ j, (∫ x, (gradientComponent j (u i) x)^2)/2 := Finset.sum_comm
  rw [he]
  simp only [← Finset.sum_div]
  dsimp [gradientEnergy]
  ring

theorem korn_inequality (u : Displacement n) : gradientEnergy u≤2*strainEnergy u := by
  rw [korn_identity]
  have hn : 0≤divergenceEnergy u := integral_nonneg (fun x => sq_nonneg _)
  linarith

def elasticEnergy (mu lam : ℝ) (u : Displacement n) :=
  2*mu*strainEnergy u+lam*divergenceEnergy u

theorem lame_coercivity (mu lam : ℝ) (positive : 0<mu) (bulk : 0≤lam) (u : Displacement n) :
    mu*gradientEnergy u≤elasticEnergy mu lam u := by
  have h := mul_le_mul_of_nonneg_left (korn_inequality u) positive.le
  have hd : 0≤divergenceEnergy u := integral_nonneg (fun x => sq_nonneg _)
  dsimp [elasticEnergy]
  nlinarith [mul_nonneg bulk hd]
open Filter
open scoped Topology RealInnerProductSpace

abbrev L2Matrix (n : ℕ) := Fin n → Fin n → Lp ℝ 2 (volume : Measure (Space n))
def gradientL2 (u : Displacement n) : L2Matrix n :=
  fun i j => (gradientComponent j (u i)).toLp 2 volume
def l2GradientEnergy (G : L2Matrix n) := ∑ i, ∑ j, ‖G i j‖^2
def l2StrainEnergy (G : L2Matrix n) := ∑ i, ∑ j, ‖(1/2:ℝ) • (G i j+G j i)‖^2
def l2DivergenceEnergy (G : L2Matrix n) := ‖∑ i, G i i‖^2

theorem l2_norm_square (f : SchwartzMap (Space n) ℝ) :
    ‖f.toLp 2 volume‖^2=∫ x, (f x)^2 := by
  rw [← real_inner_self_eq_norm_sq,L2.inner_def]
  apply integral_congr_ae
  filter_upwards [f.coeFn_toLp 2 volume] with x hx
  simp [hx]

theorem gradient_energy_l2 (u : Displacement n) :
    l2GradientEnergy (gradientL2 u)=gradientEnergy u := by
  simp [l2GradientEnergy,gradientL2,gradientEnergy,l2_norm_square]

theorem strain_energy_l2 (u : Displacement n) :
    l2StrainEnergy (gradientL2 u)=strainEnergy u := by
  unfold l2StrainEnergy gradientL2 strainEnergy
  congr 1; funext i; congr 1; funext j
  rw [← l2_norm_square]
  congr 2

theorem divergence_energy_l2 (u : Displacement n) :
    l2DivergenceEnergy (gradientL2 u)=divergenceEnergy u := by
  unfold l2DivergenceEnergy gradientL2 divergenceEnergy
  rw [← l2_norm_square]
  congr 2
  exact (map_sum (SchwartzMap.toLpCLM ℝ ℝ 2 volume) _ _).symm

/-- Closure of actual smooth gradients. Membership does not assume Korn. -/
def AdmissibleGradient (G : L2Matrix n) : Prop :=
  G ∈ closure (Set.range (gradientL2 : Displacement n → L2Matrix n))

theorem korn_l2_identity (G : L2Matrix n) (admissible : AdmissibleGradient G) :
    2*l2StrainEnergy G=l2GradientEnergy G+l2DivergenceEnergy G := by
  apply isClosed_eq (by unfold l2StrainEnergy; fun_prop)
    (by unfold l2GradientEnergy l2DivergenceEnergy; fun_prop) |>.closure_subset_iff.mpr ?_ admissible
  rintro _ ⟨u,rfl⟩
  change 2*l2StrainEnergy (gradientL2 u)=l2GradientEnergy (gradientL2 u)+l2DivergenceEnergy (gradientL2 u)
  rw [gradient_energy_l2,strain_energy_l2,divergence_energy_l2]
  exact korn_identity u

theorem korn_l2_inequality (G : L2Matrix n) (admissible : AdmissibleGradient G) :
    l2GradientEnergy G≤2*l2StrainEnergy G := by
  rw [korn_l2_identity G admissible]
  have h : 0≤l2DivergenceEnergy G := sq_nonneg _
  linarith

/-- Quantitative gradient coercivity on the homogeneous L2 gradient completion. -/
theorem lame_l2_coercivity (mu lam : ℝ) (positive : 0<mu) (bulk : 0≤lam)
    (G : L2Matrix n) (admissible : AdmissibleGradient G) :
    mu*l2GradientEnergy G≤2*mu*l2StrainEnergy G+lam*l2DivergenceEnergy G := by
  have h := mul_le_mul_of_nonneg_left (korn_l2_inequality G admissible) positive.le
  have hd : 0≤l2DivergenceEnergy G := sq_nonneg _
  nlinarith [mul_nonneg bulk hd]
end
end PhysHorizon.Korn

