module

public import PhysHorizon.Electromagnetism

/-! Small witnesses of the reusable electrodynamic definitions, rather than
a catalogue of solved geometries. Parameters remain arbitrary real numbers. -/
set_option autoImplicit false
set_option maxHeartbeats 2000000
@[expose] public section
namespace PhysHorizon.ElectromagneticExamples
noncomputable section
open scoped ContDiff
open PhysHorizon.Electromagnetism PhysHorizon.Newton Matrix

def clock : Scalar := ⟨ContinuousLinearMap.fst ℝ ℝ (Vec 3),
  (ContinuousLinearMap.fst ℝ ℝ (Vec 3)).contDiff⟩
def coordinate (i : Fin 3) : Scalar :=
  ⟨(ContinuousLinearMap.proj i : Vec 3 →L[ℝ] ℝ).comp
    (ContinuousLinearMap.snd ℝ ℝ (Vec 3)),
    ((ContinuousLinearMap.proj i : Vec 3 →L[ℝ] ℝ).comp
      (ContinuousLinearMap.snd ℝ ℝ (Vec 3))).contDiff⟩

@[simp] theorem clock_value (z : Event) : clock.value z=z.1 := rfl
@[simp] theorem coordinate_value (i : Fin 3) (z : Event) : (coordinate i).value z=z.2 i := rfl

theorem directional_clock (v z : Event) : (directional v clock).value z=v.1 := by
  change fderiv ℝ (ContinuousLinearMap.fst ℝ ℝ (Vec 3)) z v=v.1
  rw [(ContinuousLinearMap.fst ℝ ℝ (Vec 3)).hasFDerivAt.fderiv]
  rfl

theorem directional_coordinate (v z : Event) (i : Fin 3) :
    (directional v (coordinate i)).value z=v.2 i := by
  simp [directional,coordinate]

def cosine (f : Scalar) : Scalar := ⟨fun z => Real.cos (f.value z),f.smooth.cos⟩

theorem directional_cosine (v : Event) (f : Scalar) (z : Event) :
    (directional v (cosine f)).value z=
      -Real.sin (f.value z)*(directional v f).value z := by
  simpa [directional,cosine,smul_eq_mul] using
    congrArg (fun L : Event →L[ℝ] ℝ => L v)
      (f.smooth.differentiable (by simp) z).hasFDerivAt.cos.fderiv

def rampPotential (a : ℝ) : Potential :=
  ⟨Scalar.const 0,fun i => if i=0 then clock.scale a else Scalar.const 0⟩

theorem ramp_induction (a : ℝ) (z : Event) :
    ((rampPotential a).field.electric 0).value z= -a ∧
    (((electrostaticField (rampPotential a).scalar).electric 0).value z=0) ∧
    |((rampPotential a).field.electric 0).value z-
      ((electrostaticField (rampPotential a).scalar).electric 0).value z|=|a| := by
  simp [rampPotential,Potential.field,electrostaticField,scaleVector,grad,dt,dx,
    partial_const,partial_scale,directional_clock]

def wave (amplitude k c : ℝ) : Scalar :=
  (cosine (((coordinate 2).sub (clock.scale c)).scale k)).scale amplitude

theorem directional_wave (amplitude k c : ℝ) (v z : Event) :
    (directional v (wave amplitude k c)).value z=
      -amplitude*k*Real.sin (k*(z.2 2-c*z.1))*(v.2 2-c*v.1) := by
  simp only [wave,partial_scale,directional_cosine,partial_sub,
    directional_coordinate,directional_clock,scalar_scale_value,scalar_sub_value,
    coordinate_value,clock_value]
  ring

theorem wave_dt (amplitude k c : ℝ) (z : Event) :
    (dt (wave amplitude k c)).value z=
      amplitude*k*c*Real.sin (k*(z.2 2-c*z.1)) := by
  simp [dt,directional_wave]; ring

theorem wave_dx (amplitude k c : ℝ) (z : Event) (i : Fin 3) :
    (dx i (wave amplitude k c)).value z=
      if i=2 then -amplitude*k*Real.sin (k*(z.2 2-c*z.1)) else 0 := by
  fin_cases i <;> simp [dx,directional_wave]

def planeWave (amplitude k c : ℝ) : Field where
  electric i := if i=0 then wave amplitude k c else Scalar.const 0
  magnetic i := if i=1 then (wave amplitude k c).scale (1/c) else Scalar.const 0

theorem plane_wave_maxwell (m : Medium) (amplitude k c : ℝ)
    (positive : 0<c) (speed : m.epsilon*m.mu*c^2=1) (D : Set Event) :
    m.MaxwellOn (planeWave amplitude k c) noSource D := by
  intro z hz
  have hc : c≠0 := ne_of_gt positive
  have hm : m.mu≠0 := ne_of_gt m.mu_positive
  constructor
  · simp [Medium.excitation,planeWave,div,scaleVector,dx,partial_scale,
      partial_const,wave_dx,directional_wave,noSource]
  constructor
  · simp [planeWave,div,partial_scale,dx,partial_const,wave_dx,directional_wave]
  constructor
  · intro i
    fin_cases i <;> simp [planeWave,curl,dt,partial_scale,partial_sub,partial_const,
      wave_dt,wave_dx,directional_wave,dx] <;> field_simp [hc] <;> ring
  · intro i
    fin_cases i <;> simp [Medium.excitation,planeWave,curl,scaleVector,dt,dx,
      partial_scale,partial_sub,partial_const,wave_dt,wave_dx,directional_wave,noSource,zeroVector]
    field_simp [hc,hm]
    nlinarith [congrArg (fun x : ℝ => x*(amplitude*k*Real.sin (k*(z.2 2-c*z.1)))) speed]

theorem plane_wave_origin (amplitude k c : ℝ) :
    ((planeWave amplitude k c).electric 0).value (0,0)=amplitude ∧
    ((planeWave amplitude k c).magnetic 1).value (0,0)=amplitude/c := by
  simp [planeWave,wave,cosine,coordinate_value,clock_value,div_eq_mul_inv,mul_comm]

theorem uniform_electric_particle (mass : ℝ) (positive : 0<mass) (charge : ℝ)
    (E x v : Vec 3) :
    lorentzLaw mass charge (uniformField E 0)
      (constantForce mass x v (charge • E)) Set.univ := by
  intro t ht i
  have h := constant_force_law mass positive x v (charge • E) t i
  fin_cases i <;> simpa [lorentz,uniformField,vectorValue,PhysHorizon.Bodies.cross] using h

theorem magnetic_energy_conservation (mass charge : ℝ) (B : Vector) (q : Motion 3)
    (law : lorentzLaw mass charge ⟨zeroVector,B⟩ q Set.univ) (a b : ℝ) :
    ∀ t ∈ Set.Icc a b, kinetic mass q t=kinetic mass q a := by
  have hd (t : ℝ) : HasDerivAt (kinetic mass q) 0 t := by
    simpa [vectorValue,zeroVector,dotProduct] using charged_kinetic_power mass charge _ q law t
  exact constant_of_has_deriv_right_zero
    (fun t _ => (hd t).continuousAt.continuousWithinAt)
    (fun t _ => (hd t).hasDerivWithinAt)

def chargedPlane (m : Medium) (left right : ℝ) : Interface where
  normal := ![0,0,1]
  normal_unit := by norm_num [dotProduct,Fin.sum_univ_succ]
  surfaceCharge := Scalar.const (m.epsilon*(right-left))
  surfaceCurrent := zeroVector

theorem charged_plane_boundary (m : Medium) (left right : ℝ) (D : Set Event) :
    (chargedPlane m left right).BoundaryOn
      (uniformField ![0,0,left] 0) (uniformField ![0,0,right] 0)
      (m.excitation (uniformField ![0,0,left] 0))
      (m.excitation (uniformField ![0,0,right] 0)) D := by
  intro z hz
  refine ⟨?_,?_,?_,?_⟩
  · simp [chargedPlane,Medium.excitation,uniformField,scaleVector,vectorValue,
      dotProduct,Fin.sum_univ_succ]; ring
  · simp [chargedPlane,uniformField,vectorValue,dotProduct,Fin.sum_univ_succ]
  · ext i
    fin_cases i <;> simp [chargedPlane,uniformField,vectorValue,PhysHorizon.Bodies.cross]
  · ext i
    fin_cases i <;> simp [chargedPlane,Medium.excitation,uniformField,scaleVector,
      vectorValue,zeroVector,PhysHorizon.Bodies.cross]

end
end PhysHorizon.ElectromagneticExamples
