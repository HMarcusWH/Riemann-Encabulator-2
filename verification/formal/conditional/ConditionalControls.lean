import ConditionalSpectral
import Mathlib.Tactic.FinCases

namespace Encabulator.ConditionalSpectral.Controls

private def A : Mat 2 := !![2, 1; 1, 2]
private def B : Mat 2 := !![-1, -1; -1, 3]
private def total : Mat 2 := !![1, 0; 0, 5]
private def a := Goal.lower 2 A 1
private def b := Goal.lower 2 B (-2)
private def ab := Goal.lower 2 total (-1)
private def sumProof := Certificate.add ab (.assume a) (.assume b)
private def denied (_ : Goal) := false

private theorem fixtureSum : addResult a b = some ab := by
  have matrices : A + B = total := by
    ext i j
    fin_cases i <;> fin_cases j <;> norm_num [A, B, total, Matrix.add_apply]
  have transport : Matrix.of (fun i j => B i j) = B := Matrix.ext fun _ _ => rfl
  norm_num [a, b, ab, addResult, transport, matrices]

theorem additionControls :
    sumProof.check {a,b} denied = true ∧
    sumProof.dependencies = {a,b} ∧
    (Certificate.add (.lower 2 total 0) (.assume a) (.assume b)).check {a,b} denied = false ∧
    (Certificate.add (.lower 2 A (-1)) (.assume a) (.assume b)).check {a,b} denied = false ∧
    outputCheck (addResult a (.lower 1 1 1)) a = false := by
  simp only [sumProof, Certificate.check, Certificate.goal, fixtureSum]
  decide +kernel

theorem implicationControls :
    (Certificate.weaken a (.assume a)).check {a} denied = true ∧
    (Certificate.weaken (.lower 2 A (-3)) (.assume a)).check {a} denied = true ∧
    (Certificate.weaken (.lower 2 A 2) (.assume a)).check {a} denied = false ∧
    (Certificate.weaken (.lower 2 B 0) (.assume a)).check {a} denied = false ∧
    (Certificate.positive (.positive 2 A) (.assume a)).check {a} denied = true ∧
    (Certificate.positive (.positive 2 B) (.assume a)).check {a} denied = false ∧
    outputCheck (positiveResult (.lower 2 A 0)) (.positive 2 A) = false ∧
    outputCheck (positiveResult b) (.positive 2 B) = false := by
  decide +kernel

theorem premiseControls :
    sumProof.check {a} denied = false ∧
    (Certificate.closed a).check {a} denied = false ∧
    (Certificate.closed a).check ∅ (fun g => decide (g = a)) = true ∧
    (Certificate.closed a).dependencies = ∅ ∧
    (Certificate.add (.lower 2 (A + A) 2) (.assume a) (.assume a)).dependencies = {a} ∧
    (.lower 2 !![0, 1; 0, 0] 0 : Goal).valid = false ∧
    (.lower 0 0 0 : Goal).valid = false ∧
    (.lower 25 0 0 : Goal).valid = false := by
  decide +kernel

theorem sequentControls :
    checkSequent [a,b] (.positive 2 A) denied (.positive (.positive 2 A) (.assume a)) = true ∧
    checkSequent [a,b] (.positive 2 B) denied (.positive (.positive 2 A) (.assume a)) = false ∧
    checkSequent [a,a] a denied (.assume a) = false ∧
    checkSequent [a, .lower 0 0 1] a denied (.assume a) = false ∧
    checkSequent ((List.range 65).map fun i => .lower 2 A i) a denied (.assume a) = false := by
  decide +kernel

end Encabulator.ConditionalSpectral.Controls
