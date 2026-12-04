module

public import PhysHorizon.EulerAngles

/-! The fixed-point symmetric heavy top, with ZXZ Euler angles (psi,theta,phi).
The physical law is Euler--Lagrange for an actual kinetic-minus-potential
function. Cyclic momenta, energy, reduced nutation and steady precession are
derived, rather than supplied as trajectory data. -/

set_option autoImplicit false
set_option maxHeartbeats 2000000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.HeavyTop
noncomputable section
open PhysHorizon.Newton PhysHorizon.Lagrangian PhysHorizon.EulerAngles Matrix Finset

def axial (z : State 3) := z.2.2 2+z.2.2 0*Real.cos (z.2.1 1)
def kinetic (a c : ℝ) (z : State 3) :=
  a/2*((z.2.2 1)^2+(z.2.2 0)^2*(Real.sin (z.2.1 1))^2)+c/2*(axial z)^2
def potential (d : ℝ) (z : State 3) := d*Real.cos (z.2.1 1)
def lagrangian (a c d : ℝ) (z : State 3) := kinetic a c z-potential d z
def thetaForce (a c d : ℝ) (z : State 3) :=
  a*(z.2.2 0)^2*Real.sin (z.2.1 1)*Real.cos (z.2.1 1)-
    c*axial z*z.2.2 0*Real.sin (z.2.1 1)+d*Real.sin (z.2.1 1)
def momenta (a c : ℝ) (z : State 3) : Vec 3 :=
  ![a*z.2.2 0*(Real.sin (z.2.1 1))^2+c*axial z*Real.cos (z.2.1 1),
    a*z.2.2 1,c*axial z]

theorem kinetic_body_frame (a c : ℝ) (z : State 3) :
    kinetic a c z=
      (let w := bodyOmega (z.2.1 1) (z.2.1 2) (z.2.2 0) (z.2.2 1) (z.2.2 2)
       (w ⬝ᵥ ((Matrix.diagonal (![a,a,c]:Vec 3))*ᵥw))/2) := by
  have hp := Real.sin_sq_add_cos_sq (z.2.1 2)
  simp [kinetic,axial,bodyOmega,Matrix.mulVec,dotProduct,Fin.sum_univ_succ]
  ring_nf
  rw [show Real.cos (z.2.1 2)^2=1-Real.sin (z.2.1 2)^2 by nlinarith]
  ring

theorem potential_orientation (d : ℝ) (z : State 3) :
    potential d z=d*orientation (z.2.1 0) (z.2.1 1) (z.2.1 2) 2 2 := by
  simp [potential,orientation,PhysHorizon.Frames.spinBasis,rotX,Matrix.mul_apply,Fin.sum_univ_succ]

def jet (a c d : ℝ) : Jet 3 where
  value := lagrangian a c d
  dt _ := 0
  dq z := ![0,thetaForce a c d z,0]
  dv := momenta a c
  derivative z := by
    let Q : State 3 →L[ℝ] ℝ := (ContinuousLinearMap.proj (1:Fin 3)).comp
      ((ContinuousLinearMap.fst ℝ (Vec 3) (Vec 3)).comp
        (ContinuousLinearMap.snd ℝ ℝ (Vec 3 × Vec 3)))
    let V (i : Fin 3) : State 3 →L[ℝ] ℝ := (ContinuousLinearMap.proj i).comp
      ((ContinuousLinearMap.snd ℝ (Vec 3) (Vec 3)).comp
        (ContinuousLinearMap.snd ℝ ℝ (Vec 3 × Vec 3)))
    have hq := Q.hasFDerivAt (x := z)
    have hv (i : Fin 3) := (V i).hasFDerivAt (x := z)
    have hd := (((((hv 1).pow 2).add (((hv 0).pow 2).mul (hq.sin.pow 2))).const_mul (a/2)).add
      ((((hv 2).add ((hv 0).mul hq.cos)).pow 2).const_mul (c/2))).sub (hq.cos.const_mul d)
    convert hd using 1
    · rfl
    · apply ContinuousLinearMap.ext
      intro u
      rcases u with ⟨ut,uq,uv⟩
      simp [PhysHorizon.Lagrangian.differential_apply,Q,V,axial,momenta,thetaForce,
        Fin.sum_univ_succ]
      ring

theorem energy_formula (a c d : ℝ) (q : Motion 3) (t : ℝ) :
    energy (jet a c d) q t=kinetic a c (state q t)+potential d (state q t) := by
  simp [energy,p,jet,kinetic,potential,lagrangian,momenta,axial,state,Fin.sum_univ_succ]
  ring

theorem euler_lagrange_iff (a c d : ℝ) (q : Motion 3) (D : Set ℝ) :
    EulerLagrangeOn (jet a c d) q D ↔
      ∀ t ∈ D,
        HasDerivAt (fun s => momenta a c (state q s) 0) 0 t ∧
        a*q.acceleration t 1=thetaForce a c d (state q t) ∧
        HasDerivAt (fun s => momenta a c (state q s) 2) 0 t := by
  constructor
  · intro law t ht
    refine ⟨law t ht 0,?_,law t ht 2⟩
    exact ((q.velocity_derivative t 1).const_mul a).unique (law t ht 1)
  · intro law t ht i
    obtain ⟨h0,h1,h2⟩ := law t ht
    fin_cases i
    · exact h0
    · change HasDerivAt (fun s => a*q.velocity s 1) (thetaForce a c d (state q t)) t
      rw [← h1]
      exact (q.velocity_derivative t 1).const_mul a
    · exact h2

theorem conserved_quantities (a c d : ℝ) (q : Motion 3) (t0 t1 : ℝ)
    (law : EulerLagrangeOn (jet a c d) q (Set.Icc t0 t1)) :
    ∀ t ∈ Set.Icc t0 t1,
      momenta a c (state q t) 0=momenta a c (state q t0) 0 ∧
      momenta a c (state q t) 2=momenta a c (state q t0) 2 ∧
      kinetic a c (state q t)+potential d (state q t)=
        kinetic a c (state q t0)+potential d (state q t0) := by
  have eqs := (euler_lagrange_iff a c d q _).mp law
  intro t ht
  refine ⟨?_,?_,?_⟩
  · exact constant_of_has_deriv_right_zero
      (fun s hs => (eqs s hs).1.continuousAt.continuousWithinAt)
      (fun s hs => (eqs s ⟨hs.1,hs.2.le⟩).1.hasDerivWithinAt) t ht
  · exact constant_of_has_deriv_right_zero
      (fun s hs => (eqs s hs).2.2.continuousAt.continuousWithinAt)
      (fun s hs => (eqs s ⟨hs.1,hs.2.le⟩).2.2.hasDerivWithinAt) t ht
  · simpa only [energy_formula] using
      autonomous_energy (jet a c d) q t0 t1 law (fun _ _ => rfl) t ht

def effectivePotential (a c d Ppsi Pphi theta : ℝ) :=
  (Ppsi-Pphi*Real.cos theta)^2/(2*a*(Real.sin theta)^2)+Pphi^2/(2*c)+d*Real.cos theta

theorem reduced_energy (a c d : ℝ) (ha : a ≠ 0) (hc : c ≠ 0) (z : State 3)
    (regular : Real.sin (z.2.1 1) ≠ 0) :
    kinetic a c z+potential d z=
      a/2*(z.2.2 1)^2+
        effectivePotential a c d (momenta a c z 0) (momenta a c z 2) (z.2.1 1) := by
  simp [kinetic,potential,effectivePotential,momenta]
  field_simp [ha,hc,regular]
  <;> ring

def precession (theta nu sigma : ℝ) : Motion 3 :=
  constantForce 1 ![0,theta,0] ![nu,0,sigma] 0

theorem precession_law (a c d theta nu sigma : ℝ) :
    EulerLagrangeOn (jet a c d) (precession theta nu sigma) Set.univ ↔
      Real.sin theta*(a*nu^2*Real.cos theta-c*(sigma+nu*Real.cos theta)*nu+d)=0 := by
  rw [euler_lagrange_iff]
  simp [momenta,thetaForce,axial,state,precession,constantForce]
  constructor
  · intro law
    have hh := (law 0).2.1
    apply mul_eq_zero.mp
    nlinarith
  · intro h t
    refine ⟨hasDerivAt_const _ _,?_,hasDerivAt_const _ _⟩
    have hh := mul_eq_zero.mpr h
    nlinarith

end
end PhysHorizon.HeavyTop
