module

public import PhysHorizon.KeplerTime

/-! A collision-free parabolic Kepler trajectory for every real time.
Barker's cubic clock is inverted by strict monotonicity and surjectivity;
the resulting path has two actual derivatives and satisfies Newton's law. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
@[expose] public section
namespace PhysHorizon.ParabolicKepler
noncomputable section
open PhysHorizon.Newton PhysHorizon.Frames PhysHorizon.Orbits Matrix Filter
open scoped Topology

structure Data where
  q : ℝ
  n : ℝ
  q_pos : 0<q
  n_pos : 0<n

def clock (u : ℝ) := u+u^3/3

theorem clock_derivative (u : ℝ) : HasDerivAt clock (1+u^2) u := by
  convert (hasDerivAt_id u).add (((hasDerivAt_id u).pow 3).div_const 3) using 1
  · rfl
  · simp only [id_eq]; ring

theorem clock_strictMono : StrictMono clock :=
  strictMono_of_hasDerivAt_pos clock_derivative (fun u => by positivity)

theorem clock_surjective : Function.Surjective clock := by
  have hc : Continuous clock := by unfold clock; fun_prop
  apply hc.surjective
  · apply tendsto_atTop_mono' atTop (f₁ := fun u : ℝ => u) ?_ tendsto_id
    filter_upwards [eventually_ge_atTop (0:ℝ)] with u hu
    dsimp [clock]
    nlinarith [pow_nonneg hu 3]
  · apply tendsto_atBot_mono' atBot (f₁ := fun u : ℝ => u) ?_ tendsto_id
    filter_upwards [eventually_le_atBot (0:ℝ)] with u hu
    dsimp [clock]
    nlinarith [mul_nonpos_of_nonneg_of_nonpos (sq_nonneg u) hu]

def clockIso : ℝ ≃o ℝ := clock_strictMono.orderIsoOfSurjective clock clock_surjective
def anomaly (p : Data) (t : ℝ) := clockIso.symm (p.n*t)
def factor (p : Data) (t : ℝ) := 1+(anomaly p t)^2
def rate (p : Data) (t : ℝ) := p.n/factor p t

theorem barker_equation (p : Data) (t : ℝ) : clock (anomaly p t)=p.n*t :=
  clockIso.apply_symm_apply _

theorem anomaly_derivative (p : Data) (t : ℝ) : HasDerivAt (anomaly p) (rate p t) t := by
  have hd := HasDerivAt.of_local_left_inverse clockIso.symm.continuous.continuousAt
    (clock_derivative (clockIso.symm (p.n*t))) (by positivity)
    (Eventually.of_forall (fun y => clockIso.apply_symm_apply y))
  convert hd.comp t ((hasDerivAt_id t).const_mul p.n) using 1
  · rfl
  · simp [rate,factor,anomaly,div_eq_mul_inv,mul_comm]

theorem factor_positive (p : Data) (t : ℝ) : 0<factor p t := by unfold factor; positivity

theorem rate_derivative (p : Data) (t : ℝ) :
    HasDerivAt (rate p) (-2*p.n^2*anomaly p t/factor p t^3) t := by
  have hf := ((anomaly_derivative p t).pow 2).const_add 1
  convert (hasDerivAt_const t p.n).div hf (factor_positive p t).ne' using 1
  · rfl
  · dsimp [rate]
    field_simp [(factor_positive p t).ne']
    dsimp [factor]
    ring

def position (p : Data) (t : ℝ) : Vec 3 :=
  ![p.q*(1-(anomaly p t)^2),2*p.q*anomaly p t,0]
def velocity (p : Data) (t : ℝ) : Vec 3 :=
  ![-2*p.q*anomaly p t*rate p t,2*p.q*rate p t,0]

theorem position_derivative (p : Data) (t : ℝ) (i : Fin 3) :
    HasDerivAt (fun s => position p s i) (velocity p t i) t := by
  fin_cases i
  · convert (((anomaly_derivative p t).pow 2).const_sub 1).const_mul p.q using 1
    · rfl
    · dsimp [velocity]; ring
  · exact (anomaly_derivative p t).const_mul (2*p.q)
  · exact hasDerivAt_const t 0

theorem velocity_derivative (p : Data) (t : ℝ) (i : Fin 3) :
    HasDerivAt (fun s => velocity p s i) ((-2*p.n^2/factor p t^3)*position p t i) t := by
  have hn := (factor_positive p t).ne'
  fin_cases i
  · convert ((anomaly_derivative p t).const_mul (-2*p.q)).mul (rate_derivative p t) using 1
    · rfl
    · dsimp [position,rate,factor]; field_simp; ring
  · convert (rate_derivative p t).const_mul (2*p.q) using 1
    · rfl
    · dsimp [position]; ring
  · simpa [position,velocity] using hasDerivAt_const t (0:ℝ)

def motion (p : Data) : Motion 3 where
  position := position p
  velocity := velocity p
  acceleration t := (-2*p.n^2/factor p t^3) • position p t
  position_derivative := position_derivative p
  velocity_derivative := velocity_derivative p
def mu (p : Data) := 2*p.q^3*p.n^2

theorem radius_formula (p : Data) (t : ℝ) : radius ((motion p).position t)=p.q*factor p t := by
  have hs : squared (position p t)=(p.q*factor p t)^2 := by
    simp [squared,position,factor,dotProduct,Fin.sum_univ_succ]; ring
  change Real.sqrt (squared (position p t))=_
  rw [hs,Real.sqrt_sq (mul_pos p.q_pos (factor_positive p t)).le]

theorem parabolic_law (p : Data) : KeplerOn (mu p) (motion p) Set.univ := by
  intro t _
  constructor
  · rw [← radius_square,radius_formula]
    exact sq_pos_of_pos (mul_pos p.q_pos (factor_positive p t))
  · change (-2*p.n^2/factor p t^3) • position p t=_
    rw [radius_formula]
    congr 1
    dsimp [mu]
    field_simp [p.q_pos.ne']

theorem zero_energy (p : Data) (t : ℝ) : specificEnergy (mu p) (motion p) t=0 := by
  rw [specificEnergy,radius_formula]
  simp [motion,velocity,squared,dotProduct,Fin.sum_univ_succ,rate,mu,factor]
  field_simp [p.q_pos.ne']
  <;> ring

end
end PhysHorizon.ParabolicKepler
