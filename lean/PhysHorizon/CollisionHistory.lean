module

public import PhysHorizon.Impacts
public import PhysHorizon.Canonical

/-! Finite collision histories retain geometry and free-flight intervals.
Pair laws are reused from Impacts; global conservation follows by composition.
No differentiability is asserted across a velocity jump. -/
set_option autoImplicit false
set_option maxHeartbeats 2500000
@[expose] public section
namespace PhysHorizon.CollisionHistory
noncomputable section
open PhysHorizon.Newton PhysHorizon.Impacts PhysHorizon.Canonical Finset

def flight {k : ℕ} (z : Phase k) (t : ℝ) : Phase k := (z.1+t • z.2,z.2)
def momentum {k : ℕ} (m : Vec k) (z : Phase k) : ℝ := ∑ i, m i*z.2 i
def energy {k : ℕ} (m : Vec k) (z : Phase k) : ℝ := (∑ i, m i*(z.2 i)^2)/2

def replacePair {k : ℕ} (u : Vec k) (i j : Fin k) (a b : ℝ) : Vec k :=
  fun l => if l=i then a else if l=j then b else u l

def collide {k : ℕ} (m : Vec k) (z : Phase k) (i j : Fin k) (e : ℝ) : Phase k :=
  (z.1,replacePair z.2 i j (outgoingA (m i) (m j) (z.2 i) (z.2 j) e)
    (outgoingB (m i) (m j) (z.2 i) (z.2 j) e))

theorem sum_pair_change {k : ℕ} (f : Fin k → ℝ → ℝ) (u : Vec k)
    (i j : Fin k) (different : i≠j) (a b : ℝ) :
    (∑ l, f l (replacePair u i j a b l))-(∑ l, f l (u l))=
      f i a+f j b-f i (u i)-f j (u j) := by
  have he (l : Fin k) : f l (replacePair u i j a b l)-f l (u l)=
      (if l=i then f i a-f i (u i) else 0)+
      (if l=j then f j b-f j (u j) else 0) := by
    by_cases hi : l=i
    · subst l; simp [replacePair,different]
    · by_cases hj : l=j
      · subst l; simp [replacePair,Ne.symm different]
      · simp [replacePair,hi,hj]
  rw [← Finset.sum_sub_distrib]
  simp_rw [he,Finset.sum_add_distrib]
  simp
  <;> ring

theorem collision_momentum {k : ℕ} (m : Vec k) (z : Phase k)
    (i j : Fin k) (different : i≠j) (hi : 0<m i) (hj : 0<m j) (e : ℝ) :
    momentum m (collide m z i j e)=momentum m z := by
  have h := sum_pair_change (fun l v => m l*v) z.2 i j different
    (outgoingA (m i) (m j) (z.2 i) (z.2 j) e)
    (outgoingB (m i) (m j) (z.2 i) (z.2 j) e)
  have hp := (pair_solution (m i) (m j) (z.2 i) (z.2 j) e hi hj).1
  dsimp [momentum,collide]
  linarith

theorem collision_energy_loss {k : ℕ} (m : Vec k) (z : Phase k)
    (i j : Fin k) (different : i≠j) (hi : 0<m i) (hj : 0<m j) (e : ℝ) :
    energy m z-energy m (collide m z i j e)=
      (m i*m j/(2*(m i+m j)))*(1-e^2)*(z.2 i-z.2 j)^2 := by
  have h := sum_pair_change (fun l v => m l*v^2) z.2 i j different
    (outgoingA (m i) (m j) (z.2 i) (z.2 j) e)
    (outgoingB (m i) (m j) (z.2 i) (z.2 j) e)
  have hp := pair_energy_loss (m i) (m j) (z.2 i) (z.2 j) e hi hj
  dsimp [energy,collide]
  linarith

theorem collision_passive {k : ℕ} (m : Vec k) (z : Phase k)
    (i j : Fin k) (different : i≠j) (hi : 0<m i) (hj : 0<m j)
    (e : ℝ) (he : 0≤e ∧ e≤1) :
    energy m (collide m z i j e)≤energy m z := by
  have h := collision_energy_loss m z i j different hi hj e
  have hpos : 0≤(m i*m j/(2*(m i+m j)))*(1-e^2)*(z.2 i-z.2 j)^2 :=
    mul_nonneg (mul_nonneg (by positivity) (by nlinarith [he.1,he.2])) (sq_nonneg _)
  linarith

/-- All pair gaps are checked through the entire interval, not only at
the proposed collision endpoint. Point particles are ordered along a line. -/
def SafeFlight {k : ℕ} (z : Phase k) (T : ℝ) : Prop :=
  0≤T ∧ ∀ t∈Set.Icc (0 : ℝ) T, ∀ i j : Fin k, i<j →
    (flight z t).1 i≤(flight z t).1 j

def Contact {k : ℕ} (z : Phase k) (i j : Fin k) : Prop :=
  i<j ∧ z.1 i=z.1 j ∧ z.2 j≤z.2 i

/-- For ballistic motion, checking every gap at both ends proves the entire
flight is ordered. No earlier collision can be hidden between the endpoints. -/
theorem safe_of_endpoints {k : ℕ} (z : Phase k) (T : ℝ) (duration : 0≤T)
    (initial : ∀ i j : Fin k, i<j → z.1 i≤z.1 j)
    (final : ∀ i j : Fin k, i<j → (flight z T).1 i≤(flight z T).1 j) :
    SafeFlight z T := by
  refine ⟨duration,?_⟩
  intro t ht i j hij
  have hi := initial i j hij
  have hf := final i j hij
  simp only [flight,Pi.add_apply,Pi.smul_apply,smul_eq_mul] at hf ⊢
  by_cases hv : z.2 i≤z.2 j
  · nlinarith [mul_nonneg ht.1 (sub_nonneg.mpr hv)]
  · have hh : z.2 j≤z.2 i := (le_of_not_ge hv)
    nlinarith [mul_nonneg (sub_nonneg.mpr ht.2) (sub_nonneg.mpr hh)]

inductive Step {k : ℕ} (m : Vec k) : Phase k → Phase k → Prop
  | event (z : Phase k) (T e : ℝ) (i j : Fin k)
      (safe : SafeFlight z T) (contact : Contact (flight z T) i j)
      (range : 0≤e ∧ e≤1) : Step m z (collide m (flight z T) i j e)

theorem step_conserves {k : ℕ} (m : Vec k) (positive : ∀ i, 0<m i)
    {z w : Phase k} (step : Step m z w) :
    momentum m w=momentum m z ∧ energy m w≤energy m z := by
  cases step with
  | event T e i j safe contact range =>
    have hm := collision_momentum m (flight z T) i j (ne_of_lt contact.1)
      (positive i) (positive j) e
    have he := collision_passive m (flight z T) i j (ne_of_lt contact.1)
      (positive i) (positive j) e range
    exact ⟨hm,he⟩

theorem history_conserves {k : ℕ} (m : Vec k) (positive : ∀ i, 0<m i)
    {z w : Phase k} (history : Relation.ReflTransGen (Step m) z w) :
    momentum m w=momentum m z ∧ energy m w≤energy m z := by
  induction history with
  | refl => exact ⟨rfl,le_rfl⟩
  | tail h step ih =>
    obtain ⟨hm,he⟩ := step_conserves m positive step
    exact ⟨hm.trans ih.1,he.trans ih.2⟩

/-- From a positive gap and a strictly closing velocity, the contact time
is computed. Earlier times are proved collision free. -/
theorem first_contact (x1 x2 u1 u2 : ℝ) (gap : x1<x2) (closing : u2<u1) :
    0<(x2-x1)/(u1-u2) ∧
    x1+((x2-x1)/(u1-u2))*u1=x2+((x2-x1)/(u1-u2))*u2 ∧
    ∀ t : ℝ, 0≤t → t<(x2-x1)/(u1-u2) → x1+t*u1<x2+t*u2 := by
  have hd : 0<u1-u2 := sub_pos.mpr closing
  refine ⟨div_pos (sub_pos.mpr gap) hd,?_,?_⟩
  · field_simp [hd.ne']
    <;> ring
  · intro t _ ht
    have h := (lt_div_iff₀ hd).mp ht
    nlinarith

theorem post_contact_separates (m1 m2 u1 u2 e : ℝ)
    (h1 : 0<m1) (h2 : 0<m2) (he : 0≤e) (closing : u2≤u1) :
    outgoingA m1 m2 u1 u2 e≤outgoingB m1 m2 u1 u2 e := by
  have h := (pair_solution m1 m2 u1 u2 e h1 h2).2
  nlinarith [mul_nonneg he (sub_nonneg.mpr closing)]

theorem equal_mass_exchange (m u1 u2 : ℝ) (hm : 0<m) :
    outgoingA m m u1 u2 1=u2 ∧ outgoingB m m u1 u2 1=u1 := by
  constructor <;> dsimp [outgoingA,outgoingB] <;> field_simp [hm.ne'] <;> ring

end
end PhysHorizon.CollisionHistory
