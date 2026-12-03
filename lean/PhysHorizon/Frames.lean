module

public import PhysHorizon.Mechanics

/-! Galilean spacetime in a chosen affine trivialization. A moving observer is
an actual twice differentiable time-dependent Euclidean frame, not an inertial/noninertial tag.
The base inertial structure is a physical modeling premise, not an existence
axiom. `IsInertialOn` tests every free motion, never one chosen trajectory. -/

@[expose] public section
namespace PhysHorizon.Frames
noncomputable section
open Matrix Finset PhysHorizon.Newton

abbrev Mat (n : ℕ) := Matrix (Fin n) (Fin n) ℝ
abbrev Event (n : ℕ) := ℝ × Vec n

def intervalLaw {n} (m : ℝ) (q : Motion n) (F : ℝ → Vec n) (D : Set ℝ) : Prop :=
  ∀ t ∈ D, ∀ i, m*q.acceleration t i=F t i

theorem local_first_law {n} (m : ℝ) (hm : 0<m) (q : Motion n)
    (F : ℝ → Vec n) (a b : ℝ) (law : intervalLaw m q F (Set.Icc a b))
    (zero : ∀ t ∈ Set.Icc a b, ∀ i, F t i=0) :
    ∀ t ∈ Set.Icc a b, q.velocity t=q.velocity a ∧
      q.position t=fun i => q.position a i+q.velocity a i*(t-a) := by
  have hv : ∀ t ∈ Set.Icc a b, q.velocity t=q.velocity a := by
    intro t ht
    funext i
    apply constant_of_has_deriv_right_zero
      (fun s _ => (q.velocity_derivative s i).continuousAt.continuousWithinAt) _ t ht
    intro s hs
    have hd := q.velocity_derivative s i
    have hl := law s ⟨hs.1,hs.2.le⟩ i
    rw [zero s ⟨hs.1,hs.2.le⟩ i] at hl
    have ha := (mul_eq_zero.mp hl).resolve_left hm.ne'
    simpa only [ha] using hd.hasDerivWithinAt (s := Set.Ici s)
  intro t ht
  refine ⟨hv t ht, ?_⟩
  funext i
  have hc : ContinuousOn (fun s => q.position s i-q.velocity a i*(s-a)) (Set.Icc a b) :=
    fun s _ => ((q.position_derivative s i).sub
      (((hasDerivAt_id s).sub_const a).const_mul (q.velocity a i))).continuousAt.continuousWithinAt
  have hd : ∀ s ∈ Set.Ico a b,
      HasDerivWithinAt (fun r => q.position r i-q.velocity a i*(r-a)) 0 (Set.Ici s) s := by
    intro s hs
    have h := (q.position_derivative s i).sub
      (((hasDerivAt_id s).sub_const a).const_mul (q.velocity a i))
    convert h.hasDerivWithinAt (s := Set.Ici s) using 1
    · rfl
    · simp [hv s ⟨hs.1,hs.2.le⟩]
  have h := constant_of_has_deriv_right_zero hc hd t ht
  simp only [sub_self,mul_zero,sub_zero] at h
  nlinarith

structure Frame (n : ℕ) where
  origin : Motion n
  basis : ℝ → Mat n
  rate : ℝ → Mat n
  second : ℝ → Mat n
  left_orthogonal : ∀ t, (basis t).transpose*basis t=1
  right_orthogonal : ∀ t, basis t*(basis t).transpose=1
  basis_derivative : ∀ t i j, HasDerivAt (fun s => basis s i j) (rate t i j) t
  rate_derivative : ∀ t i j, HasDerivAt (fun s => rate s i j) (second t i j) t

def Frame.toBase {n} (f : Frame n) (t : ℝ) (x : Vec n) :=
  f.origin.position t+f.basis t*ᵥx
def Frame.fromBase {n} (f : Frame n) (t : ℝ) (x : Vec n) :=
  (f.basis t).transpose*ᵥ(x-f.origin.position t)

theorem Frame.from_to {n} (f : Frame n) (t : ℝ) (x : Vec n) :
    f.fromBase t (f.toBase t x)=x := by
  simp [fromBase,toBase,f.left_orthogonal]

theorem Frame.to_from {n} (f : Frame n) (t : ℝ) (x : Vec n) :
    f.toBase t (f.fromBase t x)=x := by
  simp [fromBase,toBase,f.right_orthogonal]

def squared {n} (x : Vec n) := x ⬝ᵥ x

theorem orthogonal_dot {n} (Q : Mat n) (h : Q.transpose*Q=1) (x y : Vec n) :
    (Q*ᵥx) ⬝ᵥ (Q*ᵥy)=x ⬝ᵥ y := by
  rw [dotProduct_mulVec, ← vecMul_transpose, vecMul_vecMul, h, vecMul_one]

theorem Frame.distance_preserved {n} (f : Frame n) (t : ℝ) (x y : Vec n) :
    squared (f.toBase t x-f.toBase t y)=squared (x-y) := by
  have h : f.toBase t x-f.toBase t y=f.basis t*ᵥ(x-y) := by
    simp [toBase,mulVec_sub]
  rw [h]
  exact orthogonal_dot _ (f.left_orthogonal t) _ _

private theorem matrix_vector_derivative {n} (A B : ℝ → Mat n)
    (x v : ℝ → Vec n) (dA : ∀ t i j, HasDerivAt (fun s => A s i j) (B t i j) t)
    (dx : ∀ t i, HasDerivAt (fun s => x s i) (v t i) t) (t : ℝ) (i : Fin n) :
    HasDerivAt (fun s => (A s*ᵥx s) i) ((B t*ᵥx t) i+(A t*ᵥv t) i) t := by
  convert HasDerivAt.sum (u := Finset.univ) (fun j _ => (dA t i j).mul (dx t j)) using 1
  · funext s
    simp [mulVec,dotProduct,Finset.sum_apply,Pi.mul_apply]
  · simp [mulVec,dotProduct,Finset.sum_add_distrib]

def Frame.lift {n} (f : Frame n) (q : Motion n) : Motion n where
  position t := f.toBase t (q.position t)
  velocity t i := f.origin.velocity t i+(f.rate t*ᵥq.position t) i+(f.basis t*ᵥq.velocity t) i
  acceleration t i := f.origin.acceleration t i+(f.second t*ᵥq.position t) i+
    2*(f.rate t*ᵥq.velocity t) i+(f.basis t*ᵥq.acceleration t) i
  position_derivative t i := by
    convert (f.origin.position_derivative t i).add
      (matrix_vector_derivative f.basis f.rate q.position q.velocity
        f.basis_derivative q.position_derivative t i) using 1
    · rfl
    · ring
  velocity_derivative t i := by
    convert ((f.origin.velocity_derivative t i).add
      (matrix_vector_derivative f.rate f.second q.position q.velocity
        f.rate_derivative q.position_derivative t i)).add
      (matrix_vector_derivative f.basis f.rate q.velocity q.acceleration
        f.basis_derivative q.velocity_derivative t i) using 1
    ring

def relativeDifference {n} (q o : Motion n) : Motion n where
  position t := q.position t-o.position t
  velocity t := q.velocity t-o.velocity t
  acceleration t := q.acceleration t-o.acceleration t
  position_derivative t i := (q.position_derivative t i).sub (o.position_derivative t i)
  velocity_derivative t i := (q.velocity_derivative t i).sub (o.velocity_derivative t i)

def Frame.observe {n} (f : Frame n) (q : Motion n) : Motion n where
  position t := f.fromBase t (q.position t)
  velocity t i := ((f.rate t).transpose*ᵥ(q.position t-f.origin.position t)) i+
    ((f.basis t).transpose*ᵥ(q.velocity t-f.origin.velocity t)) i
  acceleration t i := ((f.second t).transpose*ᵥ(q.position t-f.origin.position t)) i+
    2*((f.rate t).transpose*ᵥ(q.velocity t-f.origin.velocity t)) i+
    ((f.basis t).transpose*ᵥ(q.acceleration t-f.origin.acceleration t)) i
  position_derivative t i := by
    convert matrix_vector_derivative (fun s => (f.basis s).transpose)
      (fun s => (f.rate s).transpose) (relativeDifference q f.origin).position
      (relativeDifference q f.origin).velocity (fun t i j => f.basis_derivative t j i)
      (relativeDifference q f.origin).position_derivative t i using 1
    · rfl
    · rfl
  velocity_derivative t i := by
    convert (matrix_vector_derivative (fun s => (f.rate s).transpose)
      (fun s => (f.second s).transpose) (relativeDifference q f.origin).position
      (relativeDifference q f.origin).velocity (fun t i j => f.rate_derivative t j i)
      (relativeDifference q f.origin).position_derivative t i).add
      (matrix_vector_derivative (fun s => (f.basis s).transpose)
      (fun s => (f.rate s).transpose) (relativeDifference q f.origin).velocity
      (relativeDifference q f.origin).acceleration (fun t i j => f.basis_derivative t j i)
      (relativeDifference q f.origin).velocity_derivative t i) using 1
    · rfl
    · simp only [relativeDifference]
      ring

theorem Frame.observe_lift_position {n} (f : Frame n) (q : Motion n) (t : ℝ) :
    (f.observe (f.lift q)).position t=q.position t := f.from_to t _

theorem Frame.lift_observe_position {n} (f : Frame n) (q : Motion n) (t : ℝ) :
    (f.lift (f.observe q)).position t=q.position t := f.to_from t _

def freeMotion {n} (q : Motion n) (D : Set ℝ) : Prop := ∀ t ∈ D, q.acceleration t=0

/-- A theory-relative frame property quantified over all test motions. -/
def Frame.IsInertialOn {n} (f : Frame n) (D : Set ℝ) : Prop :=
  ∀ q : Motion n, freeMotion q D → freeMotion (f.lift q) D

/-- Constructive counterexample; absent inertial evidence is not this witness. -/
def Frame.IsNoninertialOn {n} (f : Frame n) (D : Set ℝ) : Prop :=
  ∃ q : Motion n, freeMotion q D ∧ ∃ t ∈ D, (f.lift q).acceleration t ≠ 0

theorem Frame.inertial_of_rates {n} (f : Frame n) (D : Set ℝ)
    (h : ∀ t ∈ D, f.origin.acceleration t=0 ∧ f.rate t=0 ∧ f.second t=0) :
    f.IsInertialOn D := by
  intro q hq t ht
  funext i
  simp [lift,(h t ht).1,(h t ht).2.1,(h t ht).2.2,hq t ht]

theorem Frame.noninertial_not_inertial {n} (f : Frame n) (D : Set ℝ)
    (h : f.IsNoninertialOn D) : ¬f.IsInertialOn D := by
  rintro hi
  obtain ⟨q,hq,t,ht,hne⟩ := h
  exact hne (hi q hq t ht)

theorem Frame.noninertial_of_origin {n} (f : Frame n) (D : Set ℝ)
    (t : ℝ) (ht : t ∈ D) (ha : f.origin.acceleration t ≠ 0) :
    f.IsNoninertialOn D := by
  refine ⟨constantForce 1 0 0 0,?_,t,ht,?_⟩
  · intro s _; funext i; simp [constantForce]
  · intro he
    apply ha
    funext i
    have hi := congrFun he i
    simpa [Frame.lift,constantForce,Matrix.mulVec,dotProduct] using hi

def cartesian {n} (o : Motion n) (Q : Mat n) (hl : Q.transpose*Q=1)
    (hr : Q*Q.transpose=1) : Frame n where
  origin := o
  basis _ := Q
  rate _ := 0
  second _ := 0
  left_orthogonal _ := hl
  right_orthogonal _ := hr
  basis_derivative t _i _j := hasDerivAt_const t _
  rate_derivative t _i _j := hasDerivAt_const t _

theorem cartesian_observe_acceleration {n} (o q : Motion n) (Q : Mat n)
    (hl : Q.transpose*Q=1) (hr : Q*Q.transpose=1) (t : ℝ) :
    ((cartesian o Q hl hr).observe q).acceleration t=Q.transpose*ᵥ(q.acceleration t-o.acceleration t) := by
  funext i
  simp [Frame.observe,cartesian]

theorem cartesian_inertial {n} (o : Motion n) (Q : Mat n)
    (hl : Q.transpose*Q=1) (hr : Q*Q.transpose=1) (D : Set ℝ)
    (ho : freeMotion o D) : (cartesian o Q hl hr).IsInertialOn D := by
  exact Frame.inertial_of_rates _ _ (fun t ht => ⟨ho t ht,rfl,rfl⟩)

theorem cartesian_noninertial {n} (o : Motion n) (Q : Mat n)
    (hl : Q.transpose*Q=1) (hr : Q*Q.transpose=1) (D : Set ℝ)
    (t : ℝ) (ht : t ∈ D) (ha : o.acceleration t ≠ 0) :
    (cartesian o Q hl hr).IsNoninertialOn D := by
  refine ⟨constantForce 1 0 0 0,?_,t,ht,?_⟩
  · intro s _; funext i; simp [constantForce]
  · intro he
    apply ha
    funext i
    have hi := congrFun he i
    simpa [Frame.lift,cartesian,constantForce,Matrix.mulVec,dotProduct] using hi

def Frame.transportForce {n} (f : Frame n) (m : ℝ) (q : Motion n)
    (F : ℝ → Vec n) (t : ℝ) : Vec n :=
  (f.basis t).transpose*ᵥ(fun i => F t i-m*(f.origin.acceleration t i+
    (f.second t*ᵥq.position t) i+2*(f.rate t*ᵥq.velocity t) i))

def omegaMatrix {n} (f : Frame n) (t : ℝ) : Mat n := (f.basis t).transpose*f.rate t

theorem Frame.omega_skew {n} (f : Frame n) (t : ℝ) :
    (omegaMatrix f t).transpose = -omegaMatrix f t := by
  ext i j
  have hd : HasDerivAt (fun s => ((f.basis s).transpose*f.basis s) i j)
      (((f.rate t).transpose*f.basis t) i j+((f.basis t).transpose*f.rate t) i j) t := by
    convert HasDerivAt.sum (u := Finset.univ) (fun k _ =>
      (f.basis_derivative t k i).mul (f.basis_derivative t k j)) using 1
    · funext s; simp [Matrix.mul_apply,Matrix.transpose_apply,Finset.sum_apply,Pi.mul_apply]
    · simp [Matrix.mul_apply,Matrix.transpose_apply,Finset.sum_add_distrib]
  have hh : (fun s => ((f.basis s).transpose*f.basis s) i j)=(fun _ => (1:Mat n) i j) :=
    funext (fun s => congrFun (congrFun (f.left_orthogonal s) i) j)
  rw [hh] at hd
  have hz := hd.unique (hasDerivAt_const t ((1:Mat n) i j))
  have ht : (omegaMatrix f t).transpose=(f.rate t).transpose*f.basis t := by simp [omegaMatrix]
  rw [ht]
  change ((f.rate t).transpose*f.basis t) i j= -((f.basis t).transpose*f.rate t) i j
  linarith

/-- The two velocity-coupling terms combine to the factor two in Coriolis
acceleration. This is a matrix formula valid in arbitrary finite dimension. -/
theorem Frame.coriolis_term {n} (f : Frame n) (t : ℝ) (v : Vec n) :
    (f.basis t).transpose*ᵥ((2:ℝ) • (f.rate t*ᵥv))=(2:ℝ) • (omegaMatrix f t*ᵥv) := by
  rw [mulVec_smul,mulVec_mulVec]
  rfl

theorem Frame.second_law_transport {n} (f : Frame n) (m : ℝ) (q : Motion n)
    (F : ℝ → Vec n) (D : Set ℝ) (h : intervalLaw m (f.lift q) F D) :
    intervalLaw m q (f.transportForce m q F) D := by
  intro t ht i
  have hh : (fun j => F t j-m*(f.origin.acceleration t j+
      (f.second t*ᵥq.position t) j+2*(f.rate t*ᵥq.velocity t) j))=
      m • (f.basis t*ᵥq.acceleration t) := by
    funext j
    have hj := h t ht j
    dsimp [lift] at hj
    dsimp
    linarith
  simp [transportForce,hh,mulVec_smul,mulVec_mulVec,f.left_orthogonal]

def transition {n} (f g : Frame n) (t : ℝ) (x : Vec n) := g.fromBase t (f.toBase t x)

theorem transition_cocycle {n} (f g h : Frame n) (t : ℝ) (x : Vec n) :
    transition g h t (transition f g t x)=transition f h t x := by
  simp [transition,g.to_from]

/-- Full affine Galilei event map, including time translation and orthogonal
spatial transformations. Coordinates here fix one global clock unit. -/
structure Galilei (n : ℕ) where
  rotation : Mat n
  left : rotation.transpose*rotation=1
  right : rotation*rotation.transpose=1
  shift : Vec n
  boost : Vec n
  timeShift : ℝ

def Galilei.map {n} (g : Galilei n) (e : Event n) : Event n :=
  (e.1+g.timeShift,g.rotation*ᵥe.2+g.shift+e.1 • g.boost)
def Galilei.unmap {n} (g : Galilei n) (e : Event n) : Event n :=
  (e.1-g.timeShift,g.rotation.transpose*ᵥ(e.2-g.shift-(e.1-g.timeShift) • g.boost))

theorem Galilei.unmap_map {n} (g : Galilei n) (e : Event n) : g.unmap (g.map e)=e := by
  apply Prod.ext
  · simp [unmap,map]
  · have h : g.rotation*ᵥe.2+g.shift+e.1 • g.boost-g.shift-e.1 • g.boost=g.rotation*ᵥe.2 := by abel
    simpa [unmap,map,h,mulVec_mulVec,g.left]

theorem Galilei.map_unmap {n} (g : Galilei n) (e : Event n) : g.map (g.unmap e)=e := by
  apply Prod.ext
  · simp [unmap,map]
  · simp only [unmap,map,Prod.fst,Prod.snd,mulVec_mulVec,g.right,one_mulVec]
    abel

theorem Galilei.time_interval {n} (g : Galilei n) (e f : Event n) :
    (g.map e).1-(g.map f).1=e.1-f.1 := by dsimp [map]; ring

theorem Galilei.simultaneous_distance {n} (g : Galilei n) (t : ℝ) (x y : Vec n) :
    squared ((g.map (t,x)).2-(g.map (t,y)).2)=squared (x-y) := by
  have h : (g.map (t,x)).2-(g.map (t,y)).2=g.rotation*ᵥ(x-y) := by
    simp [map,mulVec_sub]
  rw [h]
  exact orthogonal_dot _ g.left _ _

def spinBasis (ω t : ℝ) : Mat 3 :=
  ![![Real.cos (ω*t),-Real.sin (ω*t),0],
    ![Real.sin (ω*t),Real.cos (ω*t),0],![0,0,1]]
def spinRate (ω t : ℝ) : Mat 3 :=
  ![![-ω*Real.sin (ω*t),-ω*Real.cos (ω*t),0],
    ![ω*Real.cos (ω*t),-ω*Real.sin (ω*t),0],![0,0,0]]
def spinSecond (ω t : ℝ) : Mat 3 :=
  ![![-ω^2*Real.cos (ω*t),ω^2*Real.sin (ω*t),0],
    ![-ω^2*Real.sin (ω*t),-ω^2*Real.cos (ω*t),0],![0,0,0]]

theorem spin_left (ω t : ℝ) : (spinBasis ω t).transpose*spinBasis ω t=1 := by
  have h := Real.sin_sq_add_cos_sq (ω*t)
  ext i j
  fin_cases i <;> fin_cases j <;> simp only [Matrix.mul_apply,Matrix.transpose_apply] <;>
    norm_num [spinBasis,Fin.sum_univ_succ,Matrix.vecHead,Matrix.vecTail] <;> nlinarith

theorem spin_right (ω t : ℝ) : spinBasis ω t*(spinBasis ω t).transpose=1 := by
  have h := Real.sin_sq_add_cos_sq (ω*t)
  ext i j
  fin_cases i <;> fin_cases j <;> simp only [Matrix.mul_apply,Matrix.transpose_apply] <;>
    norm_num [spinBasis,Fin.sum_univ_succ,Matrix.vecHead,Matrix.vecTail] <;> nlinarith

theorem spin_derivative (ω t : ℝ) (i j : Fin 3) :
    HasDerivAt (fun s => spinBasis ω s i j) (spinRate ω t i j) t := by
  have hc : HasDerivAt (fun s : ℝ => Real.cos (ω*s)) (-ω*Real.sin (ω*t)) t := by
    convert (Real.hasDerivAt_cos (ω*t)).comp t ((hasDerivAt_id t).const_mul ω) using 1
    · rfl
    · ring
  have hs : HasDerivAt (fun s : ℝ => Real.sin (ω*s)) (ω*Real.cos (ω*t)) t := by
    convert (Real.hasDerivAt_sin (ω*t)).comp t ((hasDerivAt_id t).const_mul ω) using 1
    · rfl
    · ring
  fin_cases i <;> fin_cases j <;> norm_num [spinBasis,spinRate,Matrix.vecHead,Matrix.vecTail]
  all_goals first | simpa only [neg_mul] using hc | exact hs |
    (solve | convert hs.neg using 1 <;> first | rfl | ring) |
    exact hasDerivAt_const t (0 : ℝ) | exact hasDerivAt_const t (1 : ℝ)

theorem spin_rate_derivative (ω t : ℝ) (i j : Fin 3) :
    HasDerivAt (fun s => spinRate ω s i j) (spinSecond ω t i j) t := by
  have hc : HasDerivAt (fun s : ℝ => Real.cos (ω*s)) (-ω*Real.sin (ω*t)) t := by
    convert (Real.hasDerivAt_cos (ω*t)).comp t ((hasDerivAt_id t).const_mul ω) using 1
    · rfl
    · ring
  have hs : HasDerivAt (fun s : ℝ => Real.sin (ω*s)) (ω*Real.cos (ω*t)) t := by
    convert (Real.hasDerivAt_sin (ω*t)).comp t ((hasDerivAt_id t).const_mul ω) using 1
    · rfl
    · ring
  fin_cases i <;> fin_cases j <;> norm_num [spinRate,spinSecond,Matrix.vecHead,Matrix.vecTail]
  all_goals first
    | simpa only [pow_two,mul_assoc,neg_mul,mul_neg,neg_neg] using hc.const_mul ω
    | simpa only [pow_two,mul_assoc,neg_mul,mul_neg,neg_neg] using hc.const_mul (-ω)
    | simpa only [pow_two,mul_assoc,neg_mul,mul_neg,neg_neg] using hs.const_mul (-ω)
    | exact hasDerivAt_const t (0 : ℝ)

def spin (o : Motion 3) (ω : ℝ) : Frame 3 where
  origin := o
  basis := spinBasis ω
  rate := spinRate ω
  second := spinSecond ω
  left_orthogonal := spin_left ω
  right_orthogonal := spin_right ω
  basis_derivative := spin_derivative ω
  rate_derivative := spin_rate_derivative ω

theorem spin_det (ω t : ℝ) : (spinBasis ω t).det=1 := by
  have h := Real.sin_sq_add_cos_sq (ω*t)
  have hd := Matrix.det_fin_three (spinBasis ω t)
  norm_num [spinBasis,Matrix.vecHead,Matrix.vecTail] at hd
  change (spinBasis ω t).det = _ at hd
  nlinarith

theorem spin_noninertial (o : Motion 3) (ho : o.acceleration 0=0)
    (ω : ℝ) (hw : ω ≠ 0) (D : Set ℝ) (hD : (0 : ℝ) ∈ D) :
    (spin o ω).IsNoninertialOn D := by
  refine ⟨constantForce 1 ![1,0,0] 0 0,?_,0,hD,?_⟩
  · intro t _; funext i; simp [constantForce]
  · intro h
    have hi := congrFun h 0
    norm_num [Frame.lift,spin,spinRate,spinSecond,spinBasis,constantForce,ho,
      Matrix.mulVec,dotProduct,Fin.sum_univ_succ,Matrix.vecHead,Matrix.vecTail] at hi
    exact hw hi


end
end PhysHorizon.Frames
