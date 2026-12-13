import Init
set_option maxHeartbeats 4000000
set_option linter.unusedSimpArgs false
set_option linter.unusedVariables false
theorem orbit_376527d8246f9161f5c5e290 (x0 x1 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (1 : Int) * (x0 t) + (1 : Int) * (x1 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x0 t))
    (n : Nat) :
    (-1 : Int) * ((1 : Int) * (x0 (n+0))) + (-1 : Int) * ((1 : Int) * (x0 (n+1))) + (1 : Int) * ((1 : Int) * (x0 (n+2))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t)
  let f1 := fun t : Nat => (1 : Int) * (x0 t) + (1 : Int) * (x1 t)
  let f2 := fun t : Nat => (2 : Int) * (x0 t) + (1 : Int) * (x1 t)
  change (-1 : Int) * (f0 (n+0)) + (-1 : Int) * (f0 (n+1)) + (1 : Int) * (f0 (n+2)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  dsimp only [f0, f1, f2]
  omega
#print axioms orbit_376527d8246f9161f5c5e290
theorem orbit_666d7e6c8206c71dbfae252b (x0 x1 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (1 : Int) * (x1 t))
    (h1 : ∀ t, x1 (t+1) = (2 : Int) * (x0 t) + (1 : Int) * (x1 t))
    (n : Nat) :
    (-2 : Int) * ((1 : Int) * (x1 (n+0))) + (-1 : Int) * ((1 : Int) * (x1 (n+1))) + (1 : Int) * ((1 : Int) * (x1 (n+2))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x1 t)
  let f1 := fun t : Nat => (2 : Int) * (x0 t) + (1 : Int) * (x1 t)
  let f2 := fun t : Nat => (2 : Int) * (x0 t) + (3 : Int) * (x1 t)
  change (-2 : Int) * (f0 (n+0)) + (-1 : Int) * (f0 (n+1)) + (1 : Int) * (f0 (n+2)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  dsimp only [f0, f1, f2]
  omega
#print axioms orbit_666d7e6c8206c71dbfae252b
theorem orbit_4fda3c6deaced7c78a0410d3 (x0 x1 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (3 : Int) * (x0 t) + (1 : Int) * (x1 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x0 t) + (3 : Int) * (x1 t))
    (n : Nat) :
    (8 : Int) * ((1 : Int) * (x1 (n+0))) + (-6 : Int) * ((1 : Int) * (x1 (n+1))) + (1 : Int) * ((1 : Int) * (x1 (n+2))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x1 t)
  let f1 := fun t : Nat => (1 : Int) * (x0 t) + (3 : Int) * (x1 t)
  let f2 := fun t : Nat => (6 : Int) * (x0 t) + (10 : Int) * (x1 t)
  change (8 : Int) * (f0 (n+0)) + (-6 : Int) * (f0 (n+1)) + (1 : Int) * (f0 (n+2)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  dsimp only [f0, f1, f2]
  omega
#print axioms orbit_4fda3c6deaced7c78a0410d3
theorem orbit_bdcc81520142823ca305b702 (x0 x1 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (3 : Int) * (x0 t))
    (h1 : ∀ t, x1 (t+1) = (2 : Int) * (x1 t))
    (n : Nat) :
    (6 : Int) * ((1 : Int) * (x0 (n+0)) + (1 : Int) * (x1 (n+0))) + (-5 : Int) * ((1 : Int) * (x0 (n+1)) + (1 : Int) * (x1 (n+1))) + (1 : Int) * ((1 : Int) * (x0 (n+2)) + (1 : Int) * (x1 (n+2))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t) + (1 : Int) * (x1 t)
  let f1 := fun t : Nat => (3 : Int) * (x0 t) + (2 : Int) * (x1 t)
  let f2 := fun t : Nat => (9 : Int) * (x0 t) + (4 : Int) * (x1 t)
  change (6 : Int) * (f0 (n+0)) + (-5 : Int) * (f0 (n+1)) + (1 : Int) * (f0 (n+2)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  dsimp only [f0, f1, f2]
  omega
#print axioms orbit_bdcc81520142823ca305b702
theorem orbit_d33e132ef9da7483b9ac3ed9 (x0 x1 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (1 : Int) * (x0 t) + (2 : Int) * (x1 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x0 t) + (1 : Int) * (x1 t))
    (n : Nat) :
    (-1 : Int) * ((1 : Int) * (x1 (n+0))) + (-2 : Int) * ((1 : Int) * (x1 (n+1))) + (1 : Int) * ((1 : Int) * (x1 (n+2))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x1 t)
  let f1 := fun t : Nat => (1 : Int) * (x0 t) + (1 : Int) * (x1 t)
  let f2 := fun t : Nat => (2 : Int) * (x0 t) + (3 : Int) * (x1 t)
  change (-1 : Int) * (f0 (n+0)) + (-2 : Int) * (f0 (n+1)) + (1 : Int) * (f0 (n+2)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  dsimp only [f0, f1, f2]
  omega
#print axioms orbit_d33e132ef9da7483b9ac3ed9
theorem orbit_aeb33ca36fca82a5a3b522de (x0 x1 x2 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (1 : Int) * (x1 t) + (1 : Int) * (x2 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x0 t) + (1 : Int) * (x2 t))
    (h2 : ∀ t, x2 (t+1) = (1 : Int) * (x0 t) + (1 : Int) * (x1 t))
    (n : Nat) :
    (-2 : Int) * ((1 : Int) * (x0 (n+0))) + (-1 : Int) * ((1 : Int) * (x0 (n+1))) + (1 : Int) * ((1 : Int) * (x0 (n+2))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t)
  let f1 := fun t : Nat => (1 : Int) * (x1 t) + (1 : Int) * (x2 t)
  let f2 := fun t : Nat => (2 : Int) * (x0 t) + (1 : Int) * (x1 t) + (1 : Int) * (x2 t)
  change (-2 : Int) * (f0 (n+0)) + (-1 : Int) * (f0 (n+1)) + (1 : Int) * (f0 (n+2)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1, h2]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1, h2]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  dsimp only [f0, f1, f2]
  omega
#print axioms orbit_aeb33ca36fca82a5a3b522de
theorem orbit_5502a19418a58e058cfbc505 (x0 x1 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (3 : Int) * (x0 t) + (2 : Int) * (x1 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x0 t) + (1 : Int) * (x1 t))
    (n : Nat) :
    (1 : Int) * ((1 : Int) * (x0 (n+0))) + (-4 : Int) * ((1 : Int) * (x0 (n+1))) + (1 : Int) * ((1 : Int) * (x0 (n+2))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t)
  let f1 := fun t : Nat => (3 : Int) * (x0 t) + (2 : Int) * (x1 t)
  let f2 := fun t : Nat => (11 : Int) * (x0 t) + (8 : Int) * (x1 t)
  change (1 : Int) * (f0 (n+0)) + (-4 : Int) * (f0 (n+1)) + (1 : Int) * (f0 (n+2)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  dsimp only [f0, f1, f2]
  omega
#print axioms orbit_5502a19418a58e058cfbc505
theorem orbit_27defc1b44cfd4049cd541b2 (x0 x1 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (4 : Int) * (x0 t) + (-1 : Int) * (x1 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x0 t))
    (n : Nat) :
    (1 : Int) * ((1 : Int) * (x1 (n+0))) + (-4 : Int) * ((1 : Int) * (x1 (n+1))) + (1 : Int) * ((1 : Int) * (x1 (n+2))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x1 t)
  let f1 := fun t : Nat => (1 : Int) * (x0 t)
  let f2 := fun t : Nat => (4 : Int) * (x0 t) + (-1 : Int) * (x1 t)
  change (1 : Int) * (f0 (n+0)) + (-4 : Int) * (f0 (n+1)) + (1 : Int) * (f0 (n+2)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  dsimp only [f0, f1, f2]
  omega
#print axioms orbit_27defc1b44cfd4049cd541b2
theorem orbit_ef363f85143b16237b63ba2f (x0 x1 x2 x3 x4 x5 x6 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (1 : Int) * (x1 t) + (1 : Int) * (x6 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x0 t) + (1 : Int) * (x2 t))
    (h2 : ∀ t, x2 (t+1) = (1 : Int) * (x1 t) + (1 : Int) * (x3 t))
    (h3 : ∀ t, x3 (t+1) = (1 : Int) * (x2 t) + (1 : Int) * (x4 t))
    (h4 : ∀ t, x4 (t+1) = (1 : Int) * (x3 t) + (1 : Int) * (x5 t))
    (h5 : ∀ t, x5 (t+1) = (1 : Int) * (x4 t) + (1 : Int) * (x6 t))
    (h6 : ∀ t, x6 (t+1) = (1 : Int) * (x0 t) + (1 : Int) * (x5 t))
    (n : Nat) :
    (2 : Int) * ((1 : Int) * (x0 (n+0))) + (3 : Int) * ((1 : Int) * (x0 (n+1))) + (-4 : Int) * ((1 : Int) * (x0 (n+2))) + (-1 : Int) * ((1 : Int) * (x0 (n+3))) + (1 : Int) * ((1 : Int) * (x0 (n+4))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t)
  let f1 := fun t : Nat => (1 : Int) * (x1 t) + (1 : Int) * (x6 t)
  let f2 := fun t : Nat => (2 : Int) * (x0 t) + (1 : Int) * (x2 t) + (1 : Int) * (x5 t)
  let f3 := fun t : Nat => (3 : Int) * (x1 t) + (1 : Int) * (x3 t) + (1 : Int) * (x4 t) + (3 : Int) * (x6 t)
  let f4 := fun t : Nat => (6 : Int) * (x0 t) + (4 : Int) * (x2 t) + (1 : Int) * (x3 t) + (1 : Int) * (x4 t) + (4 : Int) * (x5 t)
  change (2 : Int) * (f0 (n+0)) + (3 : Int) * (f0 (n+1)) + (-4 : Int) * (f0 (n+2)) + (-1 : Int) * (f0 (n+3)) + (1 : Int) * (f0 (n+4)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1, h2, h3, h4, h5, h6]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1, h2, h3, h4, h5, h6]
    omega
  have e2 (t : Nat) : f2 (t+1) = f3 t := by
    dsimp only [f2, f3]
    simp only [h0, h1, h2, h3, h4, h5, h6]
    omega
  have e3 (t : Nat) : f3 (t+1) = f4 t := by
    dsimp only [f3, f4]
    simp only [h0, h1, h2, h3, h4, h5, h6]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  rw [e0 (n+2), e1 (n+1), e2 (n+0)]
  rw [e0 (n+3), e1 (n+2), e2 (n+1), e3 (n+0)]
  dsimp only [f0, f1, f2, f3, f4]
  omega
#print axioms orbit_ef363f85143b16237b63ba2f
theorem orbit_cac0ef3e2dbb49bec58d013d (x0 x1 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (3 : Int) * (x0 t))
    (h1 : ∀ t, x1 (t+1) = (5 : Int) * (x1 t))
    (n : Nat) :
    (15 : Int) * ((1 : Int) * (x0 (n+0)) + (1 : Int) * (x1 (n+0))) + (-8 : Int) * ((1 : Int) * (x0 (n+1)) + (1 : Int) * (x1 (n+1))) + (1 : Int) * ((1 : Int) * (x0 (n+2)) + (1 : Int) * (x1 (n+2))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t) + (1 : Int) * (x1 t)
  let f1 := fun t : Nat => (3 : Int) * (x0 t) + (5 : Int) * (x1 t)
  let f2 := fun t : Nat => (9 : Int) * (x0 t) + (25 : Int) * (x1 t)
  change (15 : Int) * (f0 (n+0)) + (-8 : Int) * (f0 (n+1)) + (1 : Int) * (f0 (n+2)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  dsimp only [f0, f1, f2]
  omega
#print axioms orbit_cac0ef3e2dbb49bec58d013d
theorem orbit_3969ec20b59ebfd0e7d11b71 (x0 x1 x2 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (1 : Int) * (x1 t) + (1 : Int) * (x2 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x0 t) + (1 : Int) * (x2 t))
    (h2 : ∀ t, x2 (t+1) = (1 : Int) * (x0 t) + (1 : Int) * (x1 t))
    (n : Nat) :
    (-2 : Int) * ((1 : Int) * (x0 (n+0))) + (-1 : Int) * ((1 : Int) * (x0 (n+1))) + (1 : Int) * ((1 : Int) * (x0 (n+2))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t)
  let f1 := fun t : Nat => (1 : Int) * (x1 t) + (1 : Int) * (x2 t)
  let f2 := fun t : Nat => (2 : Int) * (x0 t) + (1 : Int) * (x1 t) + (1 : Int) * (x2 t)
  change (-2 : Int) * (f0 (n+0)) + (-1 : Int) * (f0 (n+1)) + (1 : Int) * (f0 (n+2)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1, h2]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1, h2]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  dsimp only [f0, f1, f2]
  omega
#print axioms orbit_3969ec20b59ebfd0e7d11b71
theorem orbit_2d738eb247b21cd01e961bc1 (x0 x1 x2 x3 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (3 : Int) * (x0 t) + (2 : Int) * (x1 t) + (1 : Int) * (x2 t))
    (h1 : ∀ t, x1 (t+1) = (2 : Int) * (x0 t) + (-3 : Int) * (x1 t) + (1 : Int) * (x3 t))
    (h2 : ∀ t, x2 (t+1) = (1 : Int) * (x0 t) + (-3 : Int) * (x2 t) + (2 : Int) * (x3 t))
    (h3 : ∀ t, x3 (t+1) = (1 : Int) * (x1 t) + (2 : Int) * (x2 t) + (3 : Int) * (x3 t))
    (n : Nat) :
    (180 : Int) * ((1 : Int) * (x0 (n+0))) + (-28 : Int) * ((1 : Int) * (x0 (n+2))) + (1 : Int) * ((1 : Int) * (x0 (n+4))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t)
  let f1 := fun t : Nat => (3 : Int) * (x0 t) + (2 : Int) * (x1 t) + (1 : Int) * (x2 t)
  let f2 := fun t : Nat => (14 : Int) * (x0 t) + (4 : Int) * (x3 t)
  let f3 := fun t : Nat => (42 : Int) * (x0 t) + (32 : Int) * (x1 t) + (22 : Int) * (x2 t) + (12 : Int) * (x3 t)
  let f4 := fun t : Nat => (212 : Int) * (x0 t) + (112 : Int) * (x3 t)
  change (180 : Int) * (f0 (n+0)) + (-28 : Int) * (f0 (n+2)) + (1 : Int) * (f0 (n+4)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1, h2, h3]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1, h2, h3]
    omega
  have e2 (t : Nat) : f2 (t+1) = f3 t := by
    dsimp only [f2, f3]
    simp only [h0, h1, h2, h3]
    omega
  have e3 (t : Nat) : f3 (t+1) = f4 t := by
    dsimp only [f3, f4]
    simp only [h0, h1, h2, h3]
    omega
  rw [e0 (n+1), e1 (n+0)]
  rw [e0 (n+3), e1 (n+2), e2 (n+1), e3 (n+0)]
  dsimp only [f0, f2, f4]
  omega
#print axioms orbit_2d738eb247b21cd01e961bc1
theorem orbit_e2f743f3d8dae6e8f9fd0ab2 (x0 x1 x2 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (3 : Int) * (x0 t))
    (h1 : ∀ t, x1 (t+1) = (-2 : Int) * (x1 t))
    (h2 : ∀ t, x2 (t+1) = (1 : Int) * (x2 t))
    (n : Nat) :
    (6 : Int) * ((1 : Int) * (x0 (n+0)) + (1 : Int) * (x1 (n+0)) + (1 : Int) * (x2 (n+0))) + (-5 : Int) * ((1 : Int) * (x0 (n+1)) + (1 : Int) * (x1 (n+1)) + (1 : Int) * (x2 (n+1))) + (-2 : Int) * ((1 : Int) * (x0 (n+2)) + (1 : Int) * (x1 (n+2)) + (1 : Int) * (x2 (n+2))) + (1 : Int) * ((1 : Int) * (x0 (n+3)) + (1 : Int) * (x1 (n+3)) + (1 : Int) * (x2 (n+3))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t) + (1 : Int) * (x1 t) + (1 : Int) * (x2 t)
  let f1 := fun t : Nat => (3 : Int) * (x0 t) + (-2 : Int) * (x1 t) + (1 : Int) * (x2 t)
  let f2 := fun t : Nat => (9 : Int) * (x0 t) + (4 : Int) * (x1 t) + (1 : Int) * (x2 t)
  let f3 := fun t : Nat => (27 : Int) * (x0 t) + (-8 : Int) * (x1 t) + (1 : Int) * (x2 t)
  change (6 : Int) * (f0 (n+0)) + (-5 : Int) * (f0 (n+1)) + (-2 : Int) * (f0 (n+2)) + (1 : Int) * (f0 (n+3)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1, h2]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1, h2]
    omega
  have e2 (t : Nat) : f2 (t+1) = f3 t := by
    dsimp only [f2, f3]
    simp only [h0, h1, h2]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  rw [e0 (n+2), e1 (n+1), e2 (n+0)]
  dsimp only [f0, f1, f2, f3]
  omega
#print axioms orbit_e2f743f3d8dae6e8f9fd0ab2
theorem orbit_1409d8ead5f9f9a8a1b5ec73 (x0 x1 x2 x3 x4 x5 x6 x7 x8 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (1 : Int) * (x1 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x0 t) + (1 : Int) * (x2 t))
    (h2 : ∀ t, x2 (t+1) = (1 : Int) * (x1 t) + (1 : Int) * (x3 t))
    (h3 : ∀ t, x3 (t+1) = (1 : Int) * (x2 t) + (1 : Int) * (x4 t))
    (h4 : ∀ t, x4 (t+1) = (1 : Int) * (x3 t) + (1 : Int) * (x5 t))
    (h5 : ∀ t, x5 (t+1) = (1 : Int) * (x4 t) + (1 : Int) * (x6 t))
    (h6 : ∀ t, x6 (t+1) = (1 : Int) * (x5 t) + (1 : Int) * (x7 t))
    (h7 : ∀ t, x7 (t+1) = (1 : Int) * (x6 t) + (1 : Int) * (x8 t))
    (h8 : ∀ t, x8 (t+1) = (1 : Int) * (x7 t))
    (n : Nat) :
    (215 : Int) * ((1 : Int) * (x0 (n+16))) + (-820 : Int) * ((1 : Int) * (x0 (n+18))) + (748 : Int) * ((1 : Int) * (x0 (n+20))) + (-196 : Int) * ((1 : Int) * (x0 (n+22))) + (1 : Int) * ((1 : Int) * (x0 (n+28))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t)
  let f1 := fun t : Nat => (1 : Int) * (x1 t)
  let f2 := fun t : Nat => (1 : Int) * (x0 t) + (1 : Int) * (x2 t)
  let f3 := fun t : Nat => (2 : Int) * (x1 t) + (1 : Int) * (x3 t)
  let f4 := fun t : Nat => (2 : Int) * (x0 t) + (3 : Int) * (x2 t) + (1 : Int) * (x4 t)
  let f5 := fun t : Nat => (5 : Int) * (x1 t) + (4 : Int) * (x3 t) + (1 : Int) * (x5 t)
  let f6 := fun t : Nat => (5 : Int) * (x0 t) + (9 : Int) * (x2 t) + (5 : Int) * (x4 t) + (1 : Int) * (x6 t)
  let f7 := fun t : Nat => (14 : Int) * (x1 t) + (14 : Int) * (x3 t) + (6 : Int) * (x5 t) + (1 : Int) * (x7 t)
  let f8 := fun t : Nat => (14 : Int) * (x0 t) + (28 : Int) * (x2 t) + (20 : Int) * (x4 t) + (7 : Int) * (x6 t) + (1 : Int) * (x8 t)
  let f9 := fun t : Nat => (42 : Int) * (x1 t) + (48 : Int) * (x3 t) + (27 : Int) * (x5 t) + (8 : Int) * (x7 t)
  let f10 := fun t : Nat => (42 : Int) * (x0 t) + (90 : Int) * (x2 t) + (75 : Int) * (x4 t) + (35 : Int) * (x6 t) + (8 : Int) * (x8 t)
  let f11 := fun t : Nat => (132 : Int) * (x1 t) + (165 : Int) * (x3 t) + (110 : Int) * (x5 t) + (43 : Int) * (x7 t)
  let f12 := fun t : Nat => (132 : Int) * (x0 t) + (297 : Int) * (x2 t) + (275 : Int) * (x4 t) + (153 : Int) * (x6 t) + (43 : Int) * (x8 t)
  let f13 := fun t : Nat => (429 : Int) * (x1 t) + (572 : Int) * (x3 t) + (428 : Int) * (x5 t) + (196 : Int) * (x7 t)
  let f14 := fun t : Nat => (429 : Int) * (x0 t) + (1001 : Int) * (x2 t) + (1000 : Int) * (x4 t) + (624 : Int) * (x6 t) + (196 : Int) * (x8 t)
  let f15 := fun t : Nat => (1430 : Int) * (x1 t) + (2001 : Int) * (x3 t) + (1624 : Int) * (x5 t) + (820 : Int) * (x7 t)
  let f16 := fun t : Nat => (1430 : Int) * (x0 t) + (3431 : Int) * (x2 t) + (3625 : Int) * (x4 t) + (2444 : Int) * (x6 t) + (820 : Int) * (x8 t)
  let f17 := fun t : Nat => (4861 : Int) * (x1 t) + (7056 : Int) * (x3 t) + (6069 : Int) * (x5 t) + (3264 : Int) * (x7 t)
  let f18 := fun t : Nat => (4861 : Int) * (x0 t) + (11917 : Int) * (x2 t) + (13125 : Int) * (x4 t) + (9333 : Int) * (x6 t) + (3264 : Int) * (x8 t)
  let f19 := fun t : Nat => (16778 : Int) * (x1 t) + (25042 : Int) * (x3 t) + (22458 : Int) * (x5 t) + (12597 : Int) * (x7 t)
  let f20 := fun t : Nat => (16778 : Int) * (x0 t) + (41820 : Int) * (x2 t) + (47500 : Int) * (x4 t) + (35055 : Int) * (x6 t) + (12597 : Int) * (x8 t)
  let f21 := fun t : Nat => (58598 : Int) * (x1 t) + (89320 : Int) * (x3 t) + (82555 : Int) * (x5 t) + (47652 : Int) * (x7 t)
  let f22 := fun t : Nat => (58598 : Int) * (x0 t) + (147918 : Int) * (x2 t) + (171875 : Int) * (x4 t) + (130207 : Int) * (x6 t) + (47652 : Int) * (x8 t)
  let f23 := fun t : Nat => (206516 : Int) * (x1 t) + (319793 : Int) * (x3 t) + (302082 : Int) * (x5 t) + (177859 : Int) * (x7 t)
  let f24 := fun t : Nat => (206516 : Int) * (x0 t) + (526309 : Int) * (x2 t) + (621875 : Int) * (x4 t) + (479941 : Int) * (x6 t) + (177859 : Int) * (x8 t)
  let f25 := fun t : Nat => (732825 : Int) * (x1 t) + (1148184 : Int) * (x3 t) + (1101816 : Int) * (x5 t) + (657800 : Int) * (x7 t)
  let f26 := fun t : Nat => (732825 : Int) * (x0 t) + (1881009 : Int) * (x2 t) + (2250000 : Int) * (x4 t) + (1759616 : Int) * (x6 t) + (657800 : Int) * (x8 t)
  let f27 := fun t : Nat => (2613834 : Int) * (x1 t) + (4131009 : Int) * (x3 t) + (4009616 : Int) * (x5 t) + (2417416 : Int) * (x7 t)
  let f28 := fun t : Nat => (2613834 : Int) * (x0 t) + (6744843 : Int) * (x2 t) + (8140625 : Int) * (x4 t) + (6427032 : Int) * (x6 t) + (2417416 : Int) * (x8 t)
  change (215 : Int) * (f0 (n+16)) + (-820 : Int) * (f0 (n+18)) + (748 : Int) * (f0 (n+20)) + (-196 : Int) * (f0 (n+22)) + (1 : Int) * (f0 (n+28)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e2 (t : Nat) : f2 (t+1) = f3 t := by
    dsimp only [f2, f3]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e3 (t : Nat) : f3 (t+1) = f4 t := by
    dsimp only [f3, f4]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e4 (t : Nat) : f4 (t+1) = f5 t := by
    dsimp only [f4, f5]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e5 (t : Nat) : f5 (t+1) = f6 t := by
    dsimp only [f5, f6]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e6 (t : Nat) : f6 (t+1) = f7 t := by
    dsimp only [f6, f7]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e7 (t : Nat) : f7 (t+1) = f8 t := by
    dsimp only [f7, f8]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e8 (t : Nat) : f8 (t+1) = f9 t := by
    dsimp only [f8, f9]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e9 (t : Nat) : f9 (t+1) = f10 t := by
    dsimp only [f9, f10]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e10 (t : Nat) : f10 (t+1) = f11 t := by
    dsimp only [f10, f11]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e11 (t : Nat) : f11 (t+1) = f12 t := by
    dsimp only [f11, f12]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e12 (t : Nat) : f12 (t+1) = f13 t := by
    dsimp only [f12, f13]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e13 (t : Nat) : f13 (t+1) = f14 t := by
    dsimp only [f13, f14]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e14 (t : Nat) : f14 (t+1) = f15 t := by
    dsimp only [f14, f15]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e15 (t : Nat) : f15 (t+1) = f16 t := by
    dsimp only [f15, f16]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e16 (t : Nat) : f16 (t+1) = f17 t := by
    dsimp only [f16, f17]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e17 (t : Nat) : f17 (t+1) = f18 t := by
    dsimp only [f17, f18]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e18 (t : Nat) : f18 (t+1) = f19 t := by
    dsimp only [f18, f19]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e19 (t : Nat) : f19 (t+1) = f20 t := by
    dsimp only [f19, f20]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e20 (t : Nat) : f20 (t+1) = f21 t := by
    dsimp only [f20, f21]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e21 (t : Nat) : f21 (t+1) = f22 t := by
    dsimp only [f21, f22]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e22 (t : Nat) : f22 (t+1) = f23 t := by
    dsimp only [f22, f23]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e23 (t : Nat) : f23 (t+1) = f24 t := by
    dsimp only [f23, f24]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e24 (t : Nat) : f24 (t+1) = f25 t := by
    dsimp only [f24, f25]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e25 (t : Nat) : f25 (t+1) = f26 t := by
    dsimp only [f25, f26]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e26 (t : Nat) : f26 (t+1) = f27 t := by
    dsimp only [f26, f27]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  have e27 (t : Nat) : f27 (t+1) = f28 t := by
    dsimp only [f27, f28]
    simp only [h0, h1, h2, h3, h4, h5, h6, h7, h8]
    omega
  rw [e0 (n+15), e1 (n+14), e2 (n+13), e3 (n+12), e4 (n+11), e5 (n+10), e6 (n+9), e7 (n+8), e8 (n+7), e9 (n+6), e10 (n+5), e11 (n+4), e12 (n+3), e13 (n+2), e14 (n+1), e15 (n+0)]
  rw [e0 (n+17), e1 (n+16), e2 (n+15), e3 (n+14), e4 (n+13), e5 (n+12), e6 (n+11), e7 (n+10), e8 (n+9), e9 (n+8), e10 (n+7), e11 (n+6), e12 (n+5), e13 (n+4), e14 (n+3), e15 (n+2), e16 (n+1), e17 (n+0)]
  rw [e0 (n+19), e1 (n+18), e2 (n+17), e3 (n+16), e4 (n+15), e5 (n+14), e6 (n+13), e7 (n+12), e8 (n+11), e9 (n+10), e10 (n+9), e11 (n+8), e12 (n+7), e13 (n+6), e14 (n+5), e15 (n+4), e16 (n+3), e17 (n+2), e18 (n+1), e19 (n+0)]
  rw [e0 (n+21), e1 (n+20), e2 (n+19), e3 (n+18), e4 (n+17), e5 (n+16), e6 (n+15), e7 (n+14), e8 (n+13), e9 (n+12), e10 (n+11), e11 (n+10), e12 (n+9), e13 (n+8), e14 (n+7), e15 (n+6), e16 (n+5), e17 (n+4), e18 (n+3), e19 (n+2), e20 (n+1), e21 (n+0)]
  rw [e0 (n+27), e1 (n+26), e2 (n+25), e3 (n+24), e4 (n+23), e5 (n+22), e6 (n+21), e7 (n+20), e8 (n+19), e9 (n+18), e10 (n+17), e11 (n+16), e12 (n+15), e13 (n+14), e14 (n+13), e15 (n+12), e16 (n+11), e17 (n+10), e18 (n+9), e19 (n+8), e20 (n+7), e21 (n+6), e22 (n+5), e23 (n+4), e24 (n+3), e25 (n+2), e26 (n+1), e27 (n+0)]
  dsimp only [f16, f18, f20, f22, f28]
  omega
#print axioms orbit_1409d8ead5f9f9a8a1b5ec73
theorem orbit_7377b1229c4a07b24c7bd79d (x0 x1 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (2 : Int) * (x0 t) + (1 : Int) * (x1 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x0 t) + (2 : Int) * (x1 t))
    (n : Nat) :
    (3 : Int) * ((1 : Int) * (x0 (n+0))) + (-4 : Int) * ((1 : Int) * (x0 (n+1))) + (1 : Int) * ((1 : Int) * (x0 (n+2))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t)
  let f1 := fun t : Nat => (2 : Int) * (x0 t) + (1 : Int) * (x1 t)
  let f2 := fun t : Nat => (5 : Int) * (x0 t) + (4 : Int) * (x1 t)
  change (3 : Int) * (f0 (n+0)) + (-4 : Int) * (f0 (n+1)) + (1 : Int) * (f0 (n+2)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  dsimp only [f0, f1, f2]
  omega
#print axioms orbit_7377b1229c4a07b24c7bd79d
theorem orbit_8b343ae4dd46d2886c0e3c0e (x0 x1 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (3 : Int) * (x0 t))
    (h1 : ∀ t, x1 (t+1) = (3 : Int) * (x1 t))
    (n : Nat) :
    (-3 : Int) * ((1 : Int) * (x0 (n+0)) + (1 : Int) * (x1 (n+0))) + (1 : Int) * ((1 : Int) * (x0 (n+1)) + (1 : Int) * (x1 (n+1))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t) + (1 : Int) * (x1 t)
  let f1 := fun t : Nat => (3 : Int) * (x0 t) + (3 : Int) * (x1 t)
  change (-3 : Int) * (f0 (n+0)) + (1 : Int) * (f0 (n+1)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1]
    omega
  rw [e0 (n+0)]
  dsimp only [f0, f1]
  omega
#print axioms orbit_8b343ae4dd46d2886c0e3c0e
theorem orbit_965c092887b26403f038ee9a (x0 x1 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (2 : Int) * (x0 t) + (1 : Int) * (x1 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x0 t) + (-2 : Int) * (x1 t))
    (n : Nat) :
    (-5 : Int) * ((1 : Int) * (x0 (n+0))) + (1 : Int) * ((1 : Int) * (x0 (n+2))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t)
  let f1 := fun t : Nat => (2 : Int) * (x0 t) + (1 : Int) * (x1 t)
  let f2 := fun t : Nat => (5 : Int) * (x0 t)
  change (-5 : Int) * (f0 (n+0)) + (1 : Int) * (f0 (n+2)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1]
    omega
  rw [e0 (n+1), e1 (n+0)]
  dsimp only [f0, f2]
  omega
#print axioms orbit_965c092887b26403f038ee9a
theorem orbit_b3b86b1f3b2e0addb81a40db (x0 x1 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (2 : Int) * (x0 t) + (1 : Int) * (x1 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x0 t))
    (n : Nat) :
    (-1 : Int) * ((1 : Int) * (x0 (n+0))) + (-2 : Int) * ((1 : Int) * (x0 (n+1))) + (1 : Int) * ((1 : Int) * (x0 (n+2))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t)
  let f1 := fun t : Nat => (2 : Int) * (x0 t) + (1 : Int) * (x1 t)
  let f2 := fun t : Nat => (5 : Int) * (x0 t) + (2 : Int) * (x1 t)
  change (-1 : Int) * (f0 (n+0)) + (-2 : Int) * (f0 (n+1)) + (1 : Int) * (f0 (n+2)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  dsimp only [f0, f1, f2]
  omega
#print axioms orbit_b3b86b1f3b2e0addb81a40db
theorem orbit_c7e1464c8e4609d1f0e48ff7 (x0 x1 x2 x3 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (1 : Int) * (x0 t) + (3 : Int) * (x1 t) + (3 : Int) * (x2 t) + (1 : Int) * (x3 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x1 t) + (2 : Int) * (x2 t) + (1 : Int) * (x3 t))
    (h2 : ∀ t, x2 (t+1) = (1 : Int) * (x2 t) + (1 : Int) * (x3 t))
    (h3 : ∀ t, x3 (t+1) = (1 : Int) * (x3 t))
    (n : Nat) :
    (1 : Int) * ((1 : Int) * (x0 (n+0))) + (-4 : Int) * ((1 : Int) * (x0 (n+1))) + (6 : Int) * ((1 : Int) * (x0 (n+2))) + (-4 : Int) * ((1 : Int) * (x0 (n+3))) + (1 : Int) * ((1 : Int) * (x0 (n+4))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t)
  let f1 := fun t : Nat => (1 : Int) * (x0 t) + (3 : Int) * (x1 t) + (3 : Int) * (x2 t) + (1 : Int) * (x3 t)
  let f2 := fun t : Nat => (1 : Int) * (x0 t) + (6 : Int) * (x1 t) + (12 : Int) * (x2 t) + (8 : Int) * (x3 t)
  let f3 := fun t : Nat => (1 : Int) * (x0 t) + (9 : Int) * (x1 t) + (27 : Int) * (x2 t) + (27 : Int) * (x3 t)
  let f4 := fun t : Nat => (1 : Int) * (x0 t) + (12 : Int) * (x1 t) + (48 : Int) * (x2 t) + (64 : Int) * (x3 t)
  change (1 : Int) * (f0 (n+0)) + (-4 : Int) * (f0 (n+1)) + (6 : Int) * (f0 (n+2)) + (-4 : Int) * (f0 (n+3)) + (1 : Int) * (f0 (n+4)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1, h2, h3]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1, h2, h3]
    omega
  have e2 (t : Nat) : f2 (t+1) = f3 t := by
    dsimp only [f2, f3]
    simp only [h0, h1, h2, h3]
    omega
  have e3 (t : Nat) : f3 (t+1) = f4 t := by
    dsimp only [f3, f4]
    simp only [h0, h1, h2, h3]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  rw [e0 (n+2), e1 (n+1), e2 (n+0)]
  rw [e0 (n+3), e1 (n+2), e2 (n+1), e3 (n+0)]
  dsimp only [f0, f1, f2, f3, f4]
  omega
#print axioms orbit_c7e1464c8e4609d1f0e48ff7
theorem orbit_0c69f0f4f7340943f3324f7c (x0 x1 x2 x3 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (1 : Int) * (x0 t) + (1 : Int) * (x1 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x1 t) + (1 : Int) * (x2 t))
    (h2 : ∀ t, x2 (t+1) = (1 : Int) * (x2 t) + (1 : Int) * (x3 t))
    (h3 : ∀ t, x3 (t+1) = (1 : Int) * (x3 t))
    (n : Nat) :
    (1 : Int) * ((1 : Int) * (x0 (n+0))) + (-4 : Int) * ((1 : Int) * (x0 (n+1))) + (6 : Int) * ((1 : Int) * (x0 (n+2))) + (-4 : Int) * ((1 : Int) * (x0 (n+3))) + (1 : Int) * ((1 : Int) * (x0 (n+4))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t)
  let f1 := fun t : Nat => (1 : Int) * (x0 t) + (1 : Int) * (x1 t)
  let f2 := fun t : Nat => (1 : Int) * (x0 t) + (2 : Int) * (x1 t) + (1 : Int) * (x2 t)
  let f3 := fun t : Nat => (1 : Int) * (x0 t) + (3 : Int) * (x1 t) + (3 : Int) * (x2 t) + (1 : Int) * (x3 t)
  let f4 := fun t : Nat => (1 : Int) * (x0 t) + (4 : Int) * (x1 t) + (6 : Int) * (x2 t) + (4 : Int) * (x3 t)
  change (1 : Int) * (f0 (n+0)) + (-4 : Int) * (f0 (n+1)) + (6 : Int) * (f0 (n+2)) + (-4 : Int) * (f0 (n+3)) + (1 : Int) * (f0 (n+4)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1, h2, h3]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1, h2, h3]
    omega
  have e2 (t : Nat) : f2 (t+1) = f3 t := by
    dsimp only [f2, f3]
    simp only [h0, h1, h2, h3]
    omega
  have e3 (t : Nat) : f3 (t+1) = f4 t := by
    dsimp only [f3, f4]
    simp only [h0, h1, h2, h3]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  rw [e0 (n+2), e1 (n+1), e2 (n+0)]
  rw [e0 (n+3), e1 (n+2), e2 (n+1), e3 (n+0)]
  dsimp only [f0, f1, f2, f3, f4]
  omega
#print axioms orbit_0c69f0f4f7340943f3324f7c
theorem orbit_f4d8b96ac640204cb62a42cd (x0 x1 x2 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (1 : Int) * (x0 t))
    (h1 : ∀ t, x1 (t+1) = (2 : Int) * (x0 t) + (-2 : Int) * (x1 t) + (-2 : Int) * (x2 t))
    (h2 : ∀ t, x2 (t+1) = (-2 : Int) * (x0 t) + (-1 : Int) * (x1 t) + (1 : Int) * (x2 t))
    (n : Nat) :
    (4 : Int) * ((-1 : Int) * (x0 (n+0)) + (1 : Int) * (x1 (n+0)) + (-2 : Int) * (x2 (n+0))) + (-5 : Int) * ((-1 : Int) * (x0 (n+1)) + (1 : Int) * (x1 (n+1)) + (-2 : Int) * (x2 (n+1))) + (1 : Int) * ((-1 : Int) * (x0 (n+3)) + (1 : Int) * (x1 (n+3)) + (-2 : Int) * (x2 (n+3))) = 0 := by
  let f0 := fun t : Nat => (-1 : Int) * (x0 t) + (1 : Int) * (x1 t) + (-2 : Int) * (x2 t)
  let f1 := fun t : Nat => (5 : Int) * (x0 t) + (-4 : Int) * (x2 t)
  let f2 := fun t : Nat => (13 : Int) * (x0 t) + (4 : Int) * (x1 t) + (-4 : Int) * (x2 t)
  let f3 := fun t : Nat => (29 : Int) * (x0 t) + (-4 : Int) * (x1 t) + (-12 : Int) * (x2 t)
  change (4 : Int) * (f0 (n+0)) + (-5 : Int) * (f0 (n+1)) + (1 : Int) * (f0 (n+3)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1, h2]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1, h2]
    omega
  have e2 (t : Nat) : f2 (t+1) = f3 t := by
    dsimp only [f2, f3]
    simp only [h0, h1, h2]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+2), e1 (n+1), e2 (n+0)]
  dsimp only [f0, f1, f3]
  omega
#print axioms orbit_f4d8b96ac640204cb62a42cd
theorem orbit_3d7164118e605cf76a2108de (x0 x1 x2 x3 x4 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (1 : Int) * (x0 t) + (1 : Int) * (x1 t) + (1 : Int) * (x2 t) + (1 : Int) * (x3 t) + (1 : Int) * (x4 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x1 t) + (2 : Int) * (x2 t) + (3 : Int) * (x3 t) + (4 : Int) * (x4 t))
    (h2 : ∀ t, x2 (t+1) = (1 : Int) * (x2 t) + (3 : Int) * (x3 t) + (6 : Int) * (x4 t))
    (h3 : ∀ t, x3 (t+1) = (1 : Int) * (x3 t) + (4 : Int) * (x4 t))
    (h4 : ∀ t, x4 (t+1) = (1 : Int) * (x4 t))
    (n : Nat) :
    (-1 : Int) * ((1 : Int) * (x0 (n+0))) + (5 : Int) * ((1 : Int) * (x0 (n+1))) + (-10 : Int) * ((1 : Int) * (x0 (n+2))) + (10 : Int) * ((1 : Int) * (x0 (n+3))) + (-5 : Int) * ((1 : Int) * (x0 (n+4))) + (1 : Int) * ((1 : Int) * (x0 (n+5))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t)
  let f1 := fun t : Nat => (1 : Int) * (x0 t) + (1 : Int) * (x1 t) + (1 : Int) * (x2 t) + (1 : Int) * (x3 t) + (1 : Int) * (x4 t)
  let f2 := fun t : Nat => (1 : Int) * (x0 t) + (2 : Int) * (x1 t) + (4 : Int) * (x2 t) + (8 : Int) * (x3 t) + (16 : Int) * (x4 t)
  let f3 := fun t : Nat => (1 : Int) * (x0 t) + (3 : Int) * (x1 t) + (9 : Int) * (x2 t) + (27 : Int) * (x3 t) + (81 : Int) * (x4 t)
  let f4 := fun t : Nat => (1 : Int) * (x0 t) + (4 : Int) * (x1 t) + (16 : Int) * (x2 t) + (64 : Int) * (x3 t) + (256 : Int) * (x4 t)
  let f5 := fun t : Nat => (1 : Int) * (x0 t) + (5 : Int) * (x1 t) + (25 : Int) * (x2 t) + (125 : Int) * (x3 t) + (625 : Int) * (x4 t)
  change (-1 : Int) * (f0 (n+0)) + (5 : Int) * (f0 (n+1)) + (-10 : Int) * (f0 (n+2)) + (10 : Int) * (f0 (n+3)) + (-5 : Int) * (f0 (n+4)) + (1 : Int) * (f0 (n+5)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1, h2, h3, h4]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1, h2, h3, h4]
    omega
  have e2 (t : Nat) : f2 (t+1) = f3 t := by
    dsimp only [f2, f3]
    simp only [h0, h1, h2, h3, h4]
    omega
  have e3 (t : Nat) : f3 (t+1) = f4 t := by
    dsimp only [f3, f4]
    simp only [h0, h1, h2, h3, h4]
    omega
  have e4 (t : Nat) : f4 (t+1) = f5 t := by
    dsimp only [f4, f5]
    simp only [h0, h1, h2, h3, h4]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  rw [e0 (n+2), e1 (n+1), e2 (n+0)]
  rw [e0 (n+3), e1 (n+2), e2 (n+1), e3 (n+0)]
  rw [e0 (n+4), e1 (n+3), e2 (n+2), e3 (n+1), e4 (n+0)]
  dsimp only [f0, f1, f2, f3, f4, f5]
  omega
#print axioms orbit_3d7164118e605cf76a2108de
theorem orbit_969af3ac56d1fd53a44c4af0 (x0 x1 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (1 : Int) * (x0 t) + (1 : Int) * (x1 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x0 t))
    (n : Nat) :
    (-1 : Int) * ((1 : Int) * (x0 (n+0))) + (-1 : Int) * ((1 : Int) * (x0 (n+1))) + (1 : Int) * ((1 : Int) * (x0 (n+2))) = 0 := by
  let f0 := fun t : Nat => (1 : Int) * (x0 t)
  let f1 := fun t : Nat => (1 : Int) * (x0 t) + (1 : Int) * (x1 t)
  let f2 := fun t : Nat => (2 : Int) * (x0 t) + (1 : Int) * (x1 t)
  change (-1 : Int) * (f0 (n+0)) + (-1 : Int) * (f0 (n+1)) + (1 : Int) * (f0 (n+2)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  dsimp only [f0, f1, f2]
  omega
#print axioms orbit_969af3ac56d1fd53a44c4af0
theorem orbit_905c1bd217a34085e27411b0 (x0 x1 x2 x3 x4 x5 : Nat → Int)
    (h0 : ∀ t, x0 (t+1) = (2 : Int) * (x0 t) + (2 : Int) * (x1 t) + (-1 : Int) * (x3 t) + (-2 : Int) * (x4 t) + (-1 : Int) * (x5 t))
    (h1 : ∀ t, x1 (t+1) = (1 : Int) * (x0 t) + (1 : Int) * (x2 t) + (2 : Int) * (x3 t) + (1 : Int) * (x4 t))
    (h2 : ∀ t, x2 (t+1) = (-2 : Int) * (x1 t) + (1 : Int) * (x5 t))
    (h3 : ∀ t, x3 (t+1) = (-2 : Int) * (x0 t) + (-2 : Int) * (x3 t) + (2 : Int) * (x4 t))
    (h4 : ∀ t, x4 (t+1) = (-2 : Int) * (x0 t) + (1 : Int) * (x2 t) + (1 : Int) * (x3 t) + (1 : Int) * (x4 t) + (2 : Int) * (x5 t))
    (h5 : ∀ t, x5 (t+1) = (1 : Int) * (x0 t) + (2 : Int) * (x1 t) + (-1 : Int) * (x3 t) + (2 : Int) * (x4 t) + (-1 : Int) * (x5 t))
    (n : Nat) :
    (72 : Int) * ((-2 : Int) * (x0 (n+0)) + (2 : Int) * (x2 (n+0)) + (1 : Int) * (x3 (n+0)) + (2 : Int) * (x4 (n+0))) + (-10 : Int) * ((-2 : Int) * (x0 (n+1)) + (2 : Int) * (x2 (n+1)) + (1 : Int) * (x3 (n+1)) + (2 : Int) * (x4 (n+1))) + (16 : Int) * ((-2 : Int) * (x0 (n+2)) + (2 : Int) * (x2 (n+2)) + (1 : Int) * (x3 (n+2)) + (2 : Int) * (x4 (n+2))) + (-7 : Int) * ((-2 : Int) * (x0 (n+3)) + (2 : Int) * (x2 (n+3)) + (1 : Int) * (x3 (n+3)) + (2 : Int) * (x4 (n+3))) + (-16 : Int) * ((-2 : Int) * (x0 (n+4)) + (2 : Int) * (x2 (n+4)) + (1 : Int) * (x3 (n+4)) + (2 : Int) * (x4 (n+4))) + (1 : Int) * ((-2 : Int) * (x0 (n+6)) + (2 : Int) * (x2 (n+6)) + (1 : Int) * (x3 (n+6)) + (2 : Int) * (x4 (n+6))) = 0 := by
  let f0 := fun t : Nat => (-2 : Int) * (x0 t) + (2 : Int) * (x2 t) + (1 : Int) * (x3 t) + (2 : Int) * (x4 t)
  let f1 := fun t : Nat => (-10 : Int) * (x0 t) + (-8 : Int) * (x1 t) + (2 : Int) * (x2 t) + (2 : Int) * (x3 t) + (8 : Int) * (x4 t) + (8 : Int) * (x5 t)
  let f2 := fun t : Nat => (-40 : Int) * (x0 t) + (-8 : Int) * (x1 t) + (-10 : Int) * (x3 t) + (40 : Int) * (x4 t) + (20 : Int) * (x5 t)
  let f3 := fun t : Nat => (-128 : Int) * (x0 t) + (-40 : Int) * (x1 t) + (32 : Int) * (x2 t) + (64 : Int) * (x3 t) + (132 : Int) * (x4 t) + (100 : Int) * (x5 t)
  let f4 := fun t : Nat => (-588 : Int) * (x0 t) + (-120 : Int) * (x1 t) + (92 : Int) * (x2 t) + (-48 : Int) * (x3 t) + (676 : Int) * (x4 t) + (324 : Int) * (x5 t)
  let f5 := fun t : Nat => (-2228 : Int) * (x0 t) + (-712 : Int) * (x1 t) + (556 : Int) * (x2 t) + (796 : Int) * (x3 t) + (2284 : Int) * (x4 t) + (1708 : Int) * (x5 t)
  let f6 := fun t : Nat => (-9620 : Int) * (x0 t) + (-2152 : Int) * (x1 t) + (1572 : Int) * (x2 t) + (-212 : Int) * (x3 t) + (11036 : Int) * (x4 t) + (5644 : Int) * (x5 t)
  change (72 : Int) * (f0 (n+0)) + (-10 : Int) * (f0 (n+1)) + (16 : Int) * (f0 (n+2)) + (-7 : Int) * (f0 (n+3)) + (-16 : Int) * (f0 (n+4)) + (1 : Int) * (f0 (n+6)) = 0
  have e0 (t : Nat) : f0 (t+1) = f1 t := by
    dsimp only [f0, f1]
    simp only [h0, h1, h2, h3, h4, h5]
    omega
  have e1 (t : Nat) : f1 (t+1) = f2 t := by
    dsimp only [f1, f2]
    simp only [h0, h1, h2, h3, h4, h5]
    omega
  have e2 (t : Nat) : f2 (t+1) = f3 t := by
    dsimp only [f2, f3]
    simp only [h0, h1, h2, h3, h4, h5]
    omega
  have e3 (t : Nat) : f3 (t+1) = f4 t := by
    dsimp only [f3, f4]
    simp only [h0, h1, h2, h3, h4, h5]
    omega
  have e4 (t : Nat) : f4 (t+1) = f5 t := by
    dsimp only [f4, f5]
    simp only [h0, h1, h2, h3, h4, h5]
    omega
  have e5 (t : Nat) : f5 (t+1) = f6 t := by
    dsimp only [f5, f6]
    simp only [h0, h1, h2, h3, h4, h5]
    omega
  rw [e0 (n+0)]
  rw [e0 (n+1), e1 (n+0)]
  rw [e0 (n+2), e1 (n+1), e2 (n+0)]
  rw [e0 (n+3), e1 (n+2), e2 (n+1), e3 (n+0)]
  rw [e0 (n+5), e1 (n+4), e2 (n+3), e3 (n+2), e4 (n+1), e5 (n+0)]
  dsimp only [f0, f1, f2, f3, f4, f6]
  omega
#print axioms orbit_905c1bd217a34085e27411b0
