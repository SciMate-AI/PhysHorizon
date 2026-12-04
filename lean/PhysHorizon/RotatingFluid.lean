module

public import PhysHorizon.FluidTransport
public import PhysHorizon.MechanicsInstances

/-! A rotating viscous liquid with a paraboloidal material free surface.
Velocity, pressure, vorticity, gravity and the kinematic/dynamic surface
conditions are checked together for arbitrary physical parameters. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
set_option backward.isDefEq.respectTransparency false
@[expose] public section
namespace PhysHorizon.RotatingFluid
noncomputable section
open PhysHorizon.Newton PhysHorizon.Continuum PhysHorizon.FluidTransport Matrix Finset

def coord (i : Fin 3) : ScalarField 3 := MechanicsInstances.affineField 0 0 (Pi.single i 1)

def radialSquare : ScalarField 3 :=
  addField ((coord 0).mul (coord 0)) ((coord 1).mul (coord 1))

def pressure (rho w g p0 : ℝ) : ScalarField 3 :=
  addField (constantField p0)
    (addField (scaleField (rho*w^2/2) radialSquare) (scaleField (-rho*g) (coord 2)))

def level (w g h : ℝ) : ScalarField 3 :=
  addField (coord 2) (addField (constantField (-h)) (scaleField (-w^2/(2*g)) radialSquare))

def flow (w : ℝ) : SmoothVelocity 3 where
  field := ![scaleField (-w) (coord 1),scaleField w (coord 0),constantField 0]
  second _ _ _ _ := 0
  derivative z i j := by
    convert hasFDerivAt_const
      ((![scaleField (-w) (coord 1),scaleField w (coord 0),constantField 0] i).grad z j) z using 1
    · funext y
      fin_cases i <;> simp [scaleField,constantField,coord,MechanicsInstances.affineField,ScalarField.mul]
    · apply ContinuousLinearMap.ext
      intro u
      fin_cases i <;> simp [scaleField,constantField,coord,MechanicsInstances.affineField,ScalarField.mul,
        Continuum.differential,PhysHorizon.Analytical.potentialDifferential,dotProductBilin]

theorem navier_stokes (rho w g p0 mu : ℝ) :
    NavierStokes (constantField rho) (flow w) (pressure rho w g p0)
      mu (fun _ => ![0,0,-rho*g]) Set.univ := by
  refine ⟨?_,?_,?_⟩
  · intro z _
    simp [Continuity,flow,divergence,massFlux,scaleField,constantField,coord,MechanicsInstances.affineField,
      ScalarField.mul,Fin.sum_univ_succ]
  · intro z _
    simp [flow,divergence,scaleField,constantField,coord,MechanicsInstances.affineField,
      ScalarField.mul,Fin.sum_univ_succ]
  · intro z _ i
    fin_cases i <;> simp [flow,material,pressure,radialSquare,addField,scaleField,constantField,coord,
      MechanicsInstances.affineField,ScalarField.mul,laplacian,Fin.sum_univ_succ,dotProduct]
    all_goals ring

theorem kinematic_surface (w g h : ℝ) (z : SpaceTime 3) :
    material (flow w).field (level w g h) z=0 := by
  simp [material,flow,level,radialSquare,addField,scaleField,constantField,coord,
    MechanicsInstances.affineField,ScalarField.mul,Fin.sum_univ_succ,dotProduct]
  ring

theorem dynamic_surface (rho w g h : ℝ) (nonzero : g≠0) (z : SpaceTime 3)
    (surface : (level w g h).value z=0) : (pressure rho w g (rho*g*h)).value z=0 := by
  simp [pressure,level,radialSquare,addField,scaleField,constantField,coord,
    MechanicsInstances.affineField,ScalarField.mul,dotProduct,Fin.sum_univ_succ] at surface ⊢
  field_simp [nonzero] at surface
  linear_combination -rho/2*surface

theorem vertical_vorticity (w : ℝ) (z : SpaceTime 3) :
    ((flow w).field 1).grad z 0-((flow w).field 0).grad z 1=2*w := by
  simp [flow,scaleField,constantField,coord,MechanicsInstances.affineField,ScalarField.mul]
  ring

theorem surface_height (w g h x y : ℝ) (nonzero : g≠0) :
    (level w g h).value (0,![x,y,h+w^2*(x^2+y^2)/(2*g)])=0 := by
  simp [level,radialSquare,addField,scaleField,constantField,coord,
    MechanicsInstances.affineField,ScalarField.mul,dotProduct,Fin.sum_univ_succ]
  ring

end
end PhysHorizon.RotatingFluid
