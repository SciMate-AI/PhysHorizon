module

public import PhysHorizon.ControlVolumes
public import Mathlib.MeasureTheory.Function.Jacobian
public import Mathlib.Analysis.Calculus.ParametricIntegral

/-! Three-dimensional moving material domains. The volume factor is the
determinant of the actual spatial derivative. Its evolution is derived from
the velocity gradient; continuity then gives local and integrated mass laws.
Arbitrary measurable reference shapes are allowed, not only moving boxes. -/
set_option autoImplicit false
set_option maxHeartbeats 3500000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.MaterialTransport
noncomputable section
open PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Continuum PhysHorizon.Analytical
open Matrix Finset MeasureTheory Filter
open scoped Topology

structure Deformation where
  point : ℝ → Vec 3 → Vec 3
  velocity : ℝ → Vec 3 → Vec 3
  jacobian : ℝ → Vec 3 → Mat 3
  jacobianRate : ℝ → Vec 3 → Mat 3
  time_derivative : ∀ t X, HasDerivAt (fun s => point s X) (velocity t X) t
  space_derivative : ∀ t X, HasFDerivAt (point t) (jacobian t X).mulVecLin.toContinuousLinearMap X
  mixed_derivative : ∀ t X i j, HasDerivAt (fun s => jacobian s X i j) (jacobianRate t X i j) t

def detRate (A B : Mat 3) :=
  (B 0 0*A 1 1*A 2 2+A 0 0*B 1 1*A 2 2+A 0 0*A 1 1*B 2 2)-
  (B 0 0*A 1 2*A 2 1+A 0 0*B 1 2*A 2 1+A 0 0*A 1 2*B 2 1)-
  (B 0 1*A 1 0*A 2 2+A 0 1*B 1 0*A 2 2+A 0 1*A 1 0*B 2 2)+
  (B 0 1*A 1 2*A 2 0+A 0 1*B 1 2*A 2 0+A 0 1*A 1 2*B 2 0)+
  (B 0 2*A 1 0*A 2 1+A 0 2*B 1 0*A 2 1+A 0 2*A 1 0*B 2 1)-
  (B 0 2*A 1 1*A 2 0+A 0 2*B 1 1*A 2 0+A 0 2*A 1 1*B 2 0)

theorem determinant_derivative (D : Deformation) (t : ℝ) (X : Vec 3) :
    HasDerivAt (fun s => (D.jacobian s X).det) (detRate (D.jacobian t X) (D.jacobianRate t X)) t := by
  have h := D.mixed_derivative t X
  convert (((((h 0 0).mul (h 1 1)).mul (h 2 2)).sub
    (((h 0 0).mul (h 1 2)).mul (h 2 1))).sub
    (((h 0 1).mul (h 1 0)).mul (h 2 2))).add
    (((h 0 1).mul (h 1 2)).mul (h 2 0)) |>.add
    (((h 0 2).mul (h 1 0)).mul (h 2 1)) |>.sub
    (((h 0 2).mul (h 1 1)).mul (h 2 0)) using 1
  · funext s
    simp [Matrix.det_fin_three]
  · dsimp [detRate]
    ring

theorem determinant_transport (A G : Mat 3) :
    detRate A (G*A)=A.det*(∑ i, G i i) := by
  simp [detRate,Matrix.mul_apply,Matrix.det_fin_three,Fin.sum_univ_succ]
  ring

def pulledDensity (rho : ScalarField 3) (D : Deformation) (t : ℝ) (X : Vec 3) :=
  rho.value (t,D.point t X)*(D.jacobian t X).det

theorem density_transport (rho : ScalarField 3) (v : VectorField 3) (D : Deformation)
    (t : ℝ) (X : Vec 3)
    (advects : D.velocity t X=Continuum.velocity v (t,D.point t X))
    (gradient : D.jacobianRate t X=Continuum.gradient v (t,D.point t X)*D.jacobian t X) :
    HasDerivAt (fun s => pulledDensity rho D s X)
      ((D.jacobian t X).det*(material v rho (t,D.point t X)+
        rho.value (t,D.point t X)*divergence v (t,D.point t X))) t := by
  have hr := (rho.derivative (t,D.point t X)).comp_hasDerivAt t
    ((hasDerivAt_id t).prodMk (D.time_derivative t X))
  have hj := determinant_derivative D t X
  rw [gradient,determinant_transport] at hj
  convert hr.mul hj using 1
  · rfl
  · simp [Continuum.differential,potentialDifferential,dotProductBilin,dotProduct,
      material,divergence,Continuum.gradient,advects,Continuum.velocity]
    ring

theorem material_mass_density (rho : ScalarField 3) (v : VectorField 3) (D : Deformation)
    (t : ℝ) (X : Vec 3)
    (advects : D.velocity t X=Continuum.velocity v (t,D.point t X))
    (gradient : D.jacobianRate t X=Continuum.gradient v (t,D.point t X)*D.jacobian t X)
    (continuity : material v rho (t,D.point t X)+rho.value (t,D.point t X)*divergence v (t,D.point t X)=0) :
    HasDerivAt (fun s => pulledDensity rho D s X) 0 t := by
  simpa [continuity] using density_transport rho v D t X advects gradient

theorem moving_mass_conserved (rho : ScalarField 3) (v : VectorField 3) (D : Deformation)
    (reference : Set (Vec 3)) (a b : ℝ)
    (advects : ∀ t∈Set.Icc a b, ∀ X∈reference,
      D.velocity t X=Continuum.velocity v (t,D.point t X))
    (gradient : ∀ t∈Set.Icc a b, ∀ X∈reference,
      D.jacobianRate t X=Continuum.gradient v (t,D.point t X)*D.jacobian t X)
    (continuity : ∀ t∈Set.Icc a b, ∀ X∈reference,
      material v rho (t,D.point t X)+rho.value (t,D.point t X)*divergence v (t,D.point t X)=0)
    (measurable : MeasurableSet reference)
    (integrable : IntegrableOn (pulledDensity rho D a) reference) :
    ∀ t∈Set.Icc a b, IntegrableOn (pulledDensity rho D t) reference ∧
      (∫ X in reference, pulledDensity rho D t X)=(∫ X in reference, pulledDensity rho D a X) := by
  intro t ht
  have he (X : Vec 3) (hX : X∈reference) : pulledDensity rho D t X=pulledDensity rho D a X := by
    have hd (s : ℝ) (hs : s∈Set.Icc a b) := material_mass_density rho v D s X
      (advects s hs X hX) (gradient s hs X hX) (continuity s hs X hX)
    exact constant_of_has_deriv_right_zero
      (fun s hs => (hd s hs).continuousAt.continuousWithinAt)
      (fun s hs => (hd s ⟨hs.1,hs.2.le⟩).hasDerivWithinAt) t ht
  have hae : pulledDensity rho D t =ᵐ[volume.restrict reference] pulledDensity rho D a :=
    (ae_restrict_mem measurable).mono he
  exact ⟨integrable.congr hae.symm,integral_congr_ae hae⟩

theorem moving_domain_integral (rho : ScalarField 3) (D : Deformation)
    (reference : Set (Vec 3)) (t : ℝ) (measurable : MeasurableSet reference)
    (injective : Set.InjOn (D.point t) reference)
    (orientation : ∀ X∈reference, 0≤(D.jacobian t X).det) :
    (∫ x in D.point t '' reference, rho.value (t,x))=
      (∫ X in reference, pulledDensity rho D t X) := by
  rw [integral_image_eq_integral_abs_det_fderiv_smul volume measurable
    (fun X _ => (D.space_derivative t X).hasFDerivWithinAt) injective]
  apply setIntegral_congr_fun measurable
  intro X hX
  have he : ((D.jacobian t X).mulVecLin.toContinuousLinearMap).det=(D.jacobian t X).det := by
    change LinearMap.det ((D.jacobian t X).mulVecLin)=(D.jacobian t X).det
    exact LinearMap.det_toLin' _
  change |((D.jacobian t X).mulVecLin.toContinuousLinearMap).det| * rho.value (t,D.point t X)=_
  rw [he,abs_of_nonneg (orientation X hX)]
  simp [pulledDensity,mul_comm]

/-- Reynolds differentiation before imposing continuity. Domination and
measurability are separate analytic obligations for this integral. -/
theorem reynolds_integral (rho : ScalarField 3) (v : VectorField 3) (D : Deformation)
    (reference : Set (Vec 3)) (t0 : ℝ) (U : Set ℝ) (neighborhood : U∈𝓝 t0)
    (bound : Vec 3 → ℝ)
    (advects : ∀ t∈U, ∀ X, D.velocity t X=Continuum.velocity v (t,D.point t X))
    (gradient : ∀ t∈U, ∀ X, D.jacobianRate t X=Continuum.gradient v (t,D.point t X)*D.jacobian t X)
    (measurable : ∀ᶠ t in 𝓝 t0, AEStronglyMeasurable (pulledDensity rho D t) (volume.restrict reference))
    (integrable : IntegrableOn (pulledDensity rho D t0) reference)
    (derivative_measurable : AEStronglyMeasurable (fun X => (D.jacobian t0 X).det*
      (material v rho (t0,D.point t0 X)+rho.value (t0,D.point t0 X)*divergence v (t0,D.point t0 X)))
      (volume.restrict reference))
    (dominated : ∀ᵐ X ∂volume.restrict reference, ∀ t∈U,
      ‖(D.jacobian t X).det*(material v rho (t,D.point t X)+
        rho.value (t,D.point t X)*divergence v (t,D.point t X))‖≤bound X)
    (bound_integrable : IntegrableOn bound reference) :
    HasDerivAt (fun t => ∫ X in reference, pulledDensity rho D t X)
      (∫ X in reference, (D.jacobian t0 X).det*(material v rho (t0,D.point t0 X)+
        rho.value (t0,D.point t0 X)*divergence v (t0,D.point t0 X))) t0 := by
  exact (hasDerivAt_integral_of_dominated_loc_of_deriv_le neighborhood measurable integrable
    derivative_measurable dominated bound_integrable (Filter.Eventually.of_forall (fun X t ht =>
      density_transport rho v D t X (advects t ht X) (gradient t ht X)))).2

/-- The conclusion is mass in the physical image of the moving body.
The change of variables and the reference-domain conservation are both proved. -/
theorem physical_mass_conserved (rho : ScalarField 3) (v : VectorField 3) (D : Deformation)
    (reference : Set (Vec 3)) (a b : ℝ) (ordered : a≤b)
    (advects : ∀ t∈Set.Icc a b, ∀ X∈reference,
      D.velocity t X=Continuum.velocity v (t,D.point t X))
    (gradient : ∀ t∈Set.Icc a b, ∀ X∈reference,
      D.jacobianRate t X=Continuum.gradient v (t,D.point t X)*D.jacobian t X)
    (continuity : ∀ t∈Set.Icc a b, ∀ X∈reference,
      material v rho (t,D.point t X)+rho.value (t,D.point t X)*divergence v (t,D.point t X)=0)
    (measurable : MeasurableSet reference)
    (integrable : IntegrableOn (pulledDensity rho D a) reference)
    (injective : ∀ t∈Set.Icc a b, Set.InjOn (D.point t) reference)
    (orientation : ∀ t∈Set.Icc a b, ∀ X∈reference, 0≤(D.jacobian t X).det) :
    ∀ t∈Set.Icc a b,
      (∫ x in D.point t '' reference, rho.value (t,x))=
        (∫ x in D.point a '' reference, rho.value (a,x)) := by
  intro t ht
  have ha : a∈Set.Icc a b := ⟨le_rfl,ordered⟩
  rw [moving_domain_integral rho D reference t measurable (injective t ht) (orientation t ht),
    moving_domain_integral rho D reference a measurable (injective a ha) (orientation a ha)]
  exact (moving_mass_conserved rho v D reference a b advects gradient continuity
    measurable integrable t ht).2

/-- Reynolds' derivative is also a derivative of the integral over the
actual physical image. The reference-to-image equality holds on a whole
neighborhood, not just at the differentiation time. -/
theorem physical_reynolds (rho : ScalarField 3) (v : VectorField 3) (D : Deformation)
    (reference : Set (Vec 3)) (t0 : ℝ) (U : Set ℝ) (neighborhood : U∈𝓝 t0)
    (reference_measurable : MeasurableSet reference)
    (injective : ∀ t∈U, Set.InjOn (D.point t) reference)
    (orientation : ∀ t∈U, ∀ X∈reference, 0≤(D.jacobian t X).det)
    (bound : Vec 3 → ℝ)
    (advects : ∀ t∈U, ∀ X, D.velocity t X=Continuum.velocity v (t,D.point t X))
    (gradient : ∀ t∈U, ∀ X, D.jacobianRate t X=Continuum.gradient v (t,D.point t X)*D.jacobian t X)
    (measurable : ∀ᶠ t in 𝓝 t0, AEStronglyMeasurable (pulledDensity rho D t) (volume.restrict reference))
    (integrable : IntegrableOn (pulledDensity rho D t0) reference)
    (derivative_measurable : AEStronglyMeasurable (fun X => (D.jacobian t0 X).det*
      (material v rho (t0,D.point t0 X)+rho.value (t0,D.point t0 X)*divergence v (t0,D.point t0 X)))
      (volume.restrict reference))
    (dominated : ∀ᵐ X ∂volume.restrict reference, ∀ t∈U,
      ‖(D.jacobian t X).det*(material v rho (t,D.point t X)+
        rho.value (t,D.point t X)*divergence v (t,D.point t X))‖≤bound X)
    (bound_integrable : IntegrableOn bound reference) :
    HasDerivAt (fun t => ∫ x in D.point t '' reference, rho.value (t,x))
      (∫ X in reference, (D.jacobian t0 X).det*(material v rho (t0,D.point t0 X)+
        rho.value (t0,D.point t0 X)*divergence v (t0,D.point t0 X))) t0 := by
  have hd := reynolds_integral rho v D reference t0 U neighborhood bound advects gradient
    measurable integrable derivative_measurable dominated bound_integrable
  apply hd.congr_of_eventuallyEq
  filter_upwards [neighborhood] with t ht
  exact moving_domain_integral rho D reference t reference_measurable (injective t ht) (orientation t ht)

end
end PhysHorizon.MaterialTransport
