module

public import PhysHorizon.Composition

@[expose] public section

namespace PhysHorizon.Contracts

open PhysHorizon.Composition
noncomputable section

def poly : List ℝ → ℝ → ℝ
  | [], _ => 0
  | c :: cs, x => c + x * poly cs x

theorem interval_add {a b lo₁ hi₁ lo₂ hi₂ lo hi : ℝ}
    (ha : lo₁ ≤ a ∧ a ≤ hi₁) (hb : lo₂ ≤ b ∧ b ≤ hi₂)
    (hl : lo ≤ lo₁ + lo₂) (hh : hi₁ + hi₂ ≤ hi) :
    lo ≤ a + b ∧ a + b ≤ hi := by constructor <;> linarith [ha.1, ha.2, hb.1, hb.2]

theorem interval_mul {a b lo₁ hi₁ lo₂ hi₂ lo hi : ℝ}
    (ha : lo₁ ≤ a ∧ a ≤ hi₁) (hb : lo₂ ≤ b ∧ b ≤ hi₂)
    (hl₁ : lo ≤ lo₁ * lo₂) (hl₂ : lo ≤ lo₁ * hi₂)
    (hl₃ : lo ≤ hi₁ * lo₂) (hl₄ : lo ≤ hi₁ * hi₂)
    (hh₁ : lo₁ * lo₂ ≤ hi) (hh₂ : lo₁ * hi₂ ≤ hi)
    (hh₃ : hi₁ * lo₂ ≤ hi) (hh₄ : hi₁ * hi₂ ≤ hi) :
    lo ≤ a * b ∧ a * b ≤ hi := by
  by_cases hb0 : 0 ≤ b
  · have hlow := mul_le_mul_of_nonneg_right ha.1 hb0
    have hupp := mul_le_mul_of_nonneg_right ha.2 hb0
    constructor
    · by_cases hl0 : 0 ≤ lo₁
      · have := mul_le_mul_of_nonneg_left hb.1 hl0; linarith
      · have := mul_le_mul_of_nonpos_left hb.2 (le_of_not_ge hl0); linarith
    · by_cases hh0 : 0 ≤ hi₁
      · have := mul_le_mul_of_nonneg_left hb.2 hh0; linarith
      · have := mul_le_mul_of_nonpos_left hb.1 (le_of_not_ge hh0); linarith
  · have hb0 : b ≤ 0 := le_of_not_ge hb0
    have hlow := mul_le_mul_of_nonpos_right ha.2 hb0
    have hupp := mul_le_mul_of_nonpos_right ha.1 hb0
    constructor
    · by_cases hh0 : 0 ≤ hi₁
      · have := mul_le_mul_of_nonneg_left hb.1 hh0; linarith
      · have := mul_le_mul_of_nonpos_left hb.2 (le_of_not_ge hh0); linarith
    · by_cases hl0 : 0 ≤ lo₁
      · have := mul_le_mul_of_nonneg_left hb.2 hl0; linarith
      · have := mul_le_mul_of_nonpos_left hb.1 (le_of_not_ge hl0); linarith

theorem restrict_bound {f g : ℝ → ℝ} {lo hi a b e : ℝ}
    (h : ∀ x, lo ≤ x → x ≤ hi → |f x - g x| ≤ e)
    (ha : lo ≤ a) (hb : b ≤ hi) :
    ∀ x, a ≤ x → x ≤ b → |f x - g x| ≤ e := by
  intro x hx hy
  exact h x (ha.trans hx) (hy.trans hb)

theorem affine_lipschitz (c k x y : ℝ) : |(c + k * x) - (c + k * y)| ≤ |k| * |x-y| := by
  have he : (c + k * x) - (c + k * y) = k * (x-y) := by ring
  rw [he, abs_mul]

theorem quadratic_lipschitz (c a b x y M : ℝ) (hx : |x| ≤ M) (hy : |y| ≤ M) :
    |(c + a*x + b*x^2) - (c + a*y + b*y^2)| ≤ (|a| + 2 * |b| * M) * |x-y| := by
  have he : (c + a*x + b*x^2) - (c + a*y + b*y^2) = (a + b*(x+y)) * (x-y) := by ring
  rw [he, abs_mul]
  have hs : |a + b*(x+y)| ≤ |a| + 2 * |b| * M := by
    calc
      _ ≤ |a| + |b*(x+y)| := abs_add_le _ _
      _ = |a| + |b| * |x+y| := by rw [abs_mul]
      _ ≤ |a| + |b| * (|x|+|y|) := by gcongr; exact abs_add_le x y
      _ ≤ |a| + 2 * |b| * M := by nlinarith [abs_nonneg b]
  exact mul_le_mul_of_nonneg_right hs (abs_nonneg _)

theorem propagate {f g q : ℝ → ℝ} {x e L : ℝ}
    (he : |f x - g x| ≤ e) (hL : 0 ≤ L)
    (hl : |q (f x) - q (g x)| ≤ L * |f x - g x|) :
    |q (f x) - q (g x)| ≤ L * e :=
  hl.trans (mul_le_mul_of_nonneg_left he hL)

end
end PhysHorizon.Contracts
