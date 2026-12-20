/-
Proof of GenerateResponse's statement (`Statements.respond_spec`), checked by
`../../gate/check.sh`.
-/
import Proofs.Probe

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

open Statements in
/-- The tools the clause grants: `lookup`. -/
abbrev RT : List (List Std.U32) := [[0x6c#u32, 0x6f#u32, 0x6f#u32, 0x6b#u32, 0x75#u32, 0x70#u32]]

/-! ## same -/

theorem same_iff_spec (a b : alloc.vec.Vec Std.U32) :
    same a b ⦃ r => (r = true ↔ a.val = b.val) ⦄ := by
  unfold same
  dsimp only
  split
  · rename_i hne
    simp only [WP.spec_ok]
    simp only [bne_iff_ne, ne_eq] at hne
    constructor
    · intro h; cases h
    · intro h
      have := congrArg List.length h
      exact absurd (by scalar_tac) hne
  · rename_i hne
    have hab : a.val.length = b.val.length := by simp at hne; scalar_tac
    unfold same_loop
    apply loop.spec_decr_nat
      (measure := fun (s : Bool × Std.Usize) => a.val.length - s.2.val)
      (inv := fun s => s.2.val ≤ a.val.length ∧
        (s.1 = true ↔ a.val.take s.2.val = b.val.take s.2.val))
    · rintro ⟨eq, i⟩ ⟨hi, heq⟩
      simp only at hi heq
      dsimp only
      unfold same_loop.body
      dsimp only
      split
      · have hlt : i.val < a.val.length := by scalar_tac
        have hltb : i.val < b.val.length := by omega
        have htake : a.val.take (i.val + 1) = b.val.take (i.val + 1) ↔
            (a.val.take i.val = b.val.take i.val ∧ a.val[i.val] = b.val[i.val]) := by
          rw [List.take_succ_eq_append_getElem hlt, List.take_succ_eq_append_getElem hltb]
          constructor
          · intro h
            have hl : (a.val.take i.val).length = (b.val.take i.val).length := by
              simp [List.length_take]; omega
            obtain ⟨h1, h2⟩ := List.append_inj h hl
            exact ⟨h1, by simpa using h2⟩
          · rintro ⟨h1, h2⟩
            rw [h1, h2]
        step*
        split
        · step*
        · step*
      · simp only [WP.spec_ok]
        have hi' : i.val = a.val.length := by scalar_tac
        rw [heq, hi', List.take_length, hab, List.take_length]
    · simp

/-! ## The tool's name and result -/

theorem granted_tool_spec : granted_tool ⦃ g => g.val ∈ RT ⦄ := by
  unfold granted_tool
  step*
  apply WP.spec_mono (push_word_spec _ s (by subst s_post; simp [Array.make]; scalar_tac))
  intro r hr
  rw [hr, s_post]
  simp [Array.make]

def hitsum (hits : alloc.vec.Vec (alloc.vec.Vec Std.U32)) : List Nat :=
  hits.val.map (fun x => x.val.length + 2)

theorem take_succ_hitsum (hits : alloc.vec.Vec (alloc.vec.Vec Std.U32)) (i : Nat)
    (h : i < hits.val.length) :
    ((hitsum hits).take (i + 1)).sum = ((hitsum hits).take i).sum + (hits.val[i].val.length + 2) := by
  unfold hitsum
  rw [List.take_succ_eq_append_getElem (by simpa using h)]
  simp

theorem with_result_spec (question : alloc.vec.Vec Std.U32)
    (hits : alloc.vec.Vec (alloc.vec.Vec Std.U32))
    (hfit : question.val.length + 46 + (hits.val.map (fun x => x.val.length + 2)).sum
      ≤ Std.Usize.max) :
    with_result question hits ⦃ _ => True ⦄ := by
  have hT : question.val.length + 46 + (hitsum hits).sum ≤ Usize.max := hfit
  unfold with_result
  step with push_all_spec as ⟨out, hout⟩
  step as ⟨s, s_post⟩
  have hs : s.val.length = 23 := by subst s_post; simp [Array.make]
  step with push_word_spec as ⟨out1, hout1⟩
  have hl1 : out1.val.length = question.val.length + 23 := by
    rw [hout1, hout]; simp [hs]
  split
  · step as ⟨s1, s1_post⟩
    have hs1 : s1.val.length = 23 := by subst s1_post; simp [Array.make]
    apply WP.spec_mono (push_word_spec out1 s1 (by omega))
    intro _ _; trivial
  · unfold with_result_loop
    apply loop.spec_decr_nat
      (measure := fun (s : alloc.vec.Vec Std.U32 × Std.Usize) => hits.val.length - s.2.val)
      (inv := fun s => s.2.val ≤ hits.val.length ∧
        s.1.val.length ≤ question.val.length + 23 + ((hitsum hits).take s.2.val).sum)
    · rintro ⟨o, k⟩ ⟨hk, ho⟩
      simp only at hk ho
      dsimp only
      unfold with_result_loop.body
      dsimp only
      split
      · have hlt : k.val < hits.val.length := by scalar_tac
        have hS := take_succ_hitsum hits k.val hlt
        have hle := take_sum_le (hitsum hits) (k.val + 1)
        have hsep : (if k > 0#usize then
            (do
              let s ← lift (Array.to_slice (Array.make 2#usize [ 59#u32, 32#u32 ]))
              push_word o s)
            else ok o) ⦃ r => r.val.length ≤ o.val.length + 2 ⦄ := by
          split
          · step as ⟨s2, s2_post⟩
            have hs2 : s2.val.length = 2 := by subst s2_post; simp [Array.make]
            apply WP.spec_mono (push_word_spec o s2 (by omega))
            intro r hr
            rw [hr, List.length_append, hs2]
          · simp
        step with hsep as ⟨o1, h1⟩
        step as ⟨v, hv⟩
        step with push_all_spec as ⟨o2, h2⟩
        step as ⟨i2, i2_post⟩
        refine ⟨by scalar_tac, ?_, by scalar_tac⟩
        rw [h2, List.length_append, i2_post, hS, hv]
        omega
      · simp
    · refine ⟨by simp, ?_⟩
      simp [hl1]

/-! ## served -/

open Statements

/-- A log that does not start with a lookup. -/
def NoLookHead : List Event → Prop
  | .look _ :: _ => False
  | _ => True

theorem served_append (T : List (List Std.U32)) :
    ∀ (L M : List Event), served T L → served T M → NoLookHead M → served T (L ++ M)
  | [], M, _, hM, _ => by simpa using hM
  | .look _ :: _, _, hL, _, _ => by simp [served] at hL
  | .gen (.Call t q) :: .look q' :: rest, M, hL, hM, hN => by
      simp only [served] at hL
      obtain ⟨h1, h2, h3⟩ := hL
      simp only [List.cons_append, served]
      exact ⟨h1, h2, served_append T rest M h3 hM hN⟩
  | .gen (.Call t q) :: [], M, _, hM, hN => by
      simp only [List.cons_append, List.nil_append]
      match M, hM, hN with
      | [], _, _ => simp [served]
      | .gen r :: rest, hM, _ => simpa [served] using hM
  | .gen (.Call t q) :: .gen r :: rest, M, hL, hM, hN => by
      simp only [served] at hL
      simp only [List.cons_append, served]
      exact served_append T (.gen r :: rest) M hL hM hN
  | .gen (.Text x) :: rest, M, hL, hM, hN => by
      simp only [served] at hL
      simp only [List.cons_append, served]
      exact served_append T rest M hL hM hN

theorem served_gen (T : List (List Std.U32)) (L : List Event) (r : Reply) (h : served T L) :
    served T (L ++ [.gen r]) :=
  served_append T L _ h (by cases r <;> simp [served]) (by simp [NoLookHead])

theorem served_call_look (T : List (List Std.U32)) (L : List Event) (t q : alloc.vec.Vec Std.U32)
    (h : served T L) (ht : t.val ∈ T) :
    served T (L ++ [.gen (.Call t q), .look q.val]) :=
  served_append T L _ h (by simp [served, ht]) (by simp [NoLookHead])

theorem gens_append (L : List Event) (M : List Event) : gens (L ++ M) = gens L + gens M := by
  simp [gens, List.filter_append]

/-! ## respond -/

/-- What the outcome says, against the log so far. -/
def OutOK (o : Outcome) (log : List Event) : Prop :=
  (∀ t, o = Outcome.ToolRefused t → t.val ∉ RT ∧ ∃ q, Event.gen (Reply.Call t q) ∈ log) ∧
  (∀ x, o = Outcome.Ok x → x.val = [] ∨ Event.gen (Reply.Text x) ∈ log)

theorem OutOK.mono {o : Outcome} {L : List Event} (M : List Event) (h : OutOK o L) :
    OutOK o (L ++ M) := by
  refine ⟨fun t ht => ?_, fun x hx => ?_⟩
  · obtain ⟨h1, q, hq⟩ := h.1 t ht
    exact ⟨h1, q, List.mem_append_left _ hq⟩
  · rcases h.2 x hx with h2 | h2
    · exact Or.inl h2
    · exact Or.inr (List.mem_append_left _ h2)

/-- Every model call in the log names a granted tool. -/
def AllGood (log : List Event) : Prop :=
  ∀ t q, Event.gen (Reply.Call t q) ∈ log → t.val ∈ RT

theorem AllGood.refuses {L : List Event} (o : Outcome) (h : AllGood L) : refuses RT L o :=
  fun t q hm hn => absurd (h t q hm) hn

theorem AllGood.append {L M : List Event} (hL : AllGood L) (hM : AllGood M) :
    AllGood (L ++ M) := by
  intro t q hm
  rcases List.mem_append.mp hm with h | h
  · exact hL t q h
  · exact hM t q h

/-- The loop's invariant over `((host, log), convo, outcome, done, round)`: while
the loop runs, every call in the log was granted; and the refusal clause holds of
the log and outcome so far. -/
def RInv {H : Type} (s : (H × List Event) × alloc.vec.Vec Std.U32 × Outcome × Bool × Std.Usize) :
    Prop :=
  s.2.2.2.2.val ≤ 3 ∧ gens s.1.2 = s.2.2.2.2.val ∧ served RT s.1.2 ∧ OutOK s.2.2.1 s.1.2 ∧
    refuses RT s.1.2 s.2.2.1 ∧ (s.2.2.2.1 = false → AllGood s.1.2)

theorem respond_holds : Statements.respond_spec := by
  intro H inst host system question hgen hlook hfit
  have hM : MAX_ROUNDS.val = 3 := by unfold MAX_ROUNDS; rfl
  unfold respond
  step with granted_tool_spec as ⟨granted, hg⟩
  step with push_all_spec as ⟨convo, hconvo⟩
  unfold respond_loop
  apply loop.spec_decr_nat
    (measure := fun (s : (H × List Event) × alloc.vec.Vec Std.U32 × Outcome × Bool × Std.Usize) =>
      3 - s.2.2.2.2.val)
    (inv := RInv)
  · rintro ⟨⟨h, log⟩, cv, o, d, rd⟩ ⟨hr3, hgens, hserved, hout, href, hgood⟩
    simp only at hr3 hgens hserved hout href hgood
    unfold respond_loop.body
    dsimp only
    split
    · rename_i hlt
      have hlt3 : rd.val < 3 := by scalar_tac
      split
      · simp only [WP.spec_ok]
        exact ⟨hserved, fun t ht => (hout.1 t ht).1, href, by omega,
          fun t ht => (hout.1 t ht).2, hout.2⟩
      · rename_i hd
        have hgood' : AllGood log := hgood (by simpa using hd)
        obtain ⟨⟨r, h1⟩, hr⟩ := hgen h system cv
        simp only [Statements.tracing, hr]
        cases r with
        | Text text =>
          step*
          dsimp only [RInv, OutOK]
          refine ⟨⟨by omega, ?_, served_gen _ _ _ hserved, ?_, ?_, by simp⟩, by omega⟩
          · rw [gens_append, hgens, round1_post]; simp [gens]
          · refine ⟨fun t ht => (by cases ht), fun x hx => ?_⟩
            cases hx
            right; simp
          · exact AllGood.refuses _ (hgood'.append (by intro t q hm; simp at hm))
        | Call tool query =>
          step with same_iff_spec as ⟨b, hb⟩
          have hRT : ∀ l : List Std.U32, l ∈ RT ↔ l = granted.val := by
            intro l
            simp only [RT, List.mem_singleton] at hg ⊢
            rw [hg]
          split
          · rename_i hbt
            have htool : tool.val ∈ RT := (hRT _).mpr (hb.mp hbt)
            obtain ⟨⟨hits, h2⟩, hl⟩ := hlook h1 query
            simp only [hl]
            step with with_result_spec question hits (hfit h1 query hits h2 hl) as ⟨convo2⟩
            step*
            have hgood2 : AllGood (log ++ [Event.gen (Reply.Call tool query)] ++
                [Event.look query.val]) := by
              refine (hgood'.append ?_).append ?_
              · intro t q hm; simp at hm; obtain ⟨rfl, rfl⟩ := hm; exact htool
              · intro t q hm; simp at hm
            dsimp only [RInv]
            refine ⟨⟨by omega, ?_, ?_, ?_, hgood2.refuses _, fun _ => hgood2⟩, by omega⟩
            · rw [gens_append, gens_append, hgens, round1_post]; simp [gens]
            · rw [List.append_assoc]; exact served_call_look _ _ _ _ hserved htool
            · exact hout.mono _ |>.mono _
          · rename_i hbf
            step*
            dsimp only [RInv, OutOK]
            refine ⟨⟨by omega, ?_, served_gen _ _ _ hserved, ?_, ?_, by simp⟩, by omega⟩
            · rw [gens_append, hgens, round1_post]; simp [gens]
            · refine ⟨fun t ht => ?_, fun x hx => (by cases hx)⟩
              cases ht
              refine ⟨fun hin => hbf (hb.mpr ((hRT _).mp hin)), query, by simp⟩
            · intro t q hm hn
              rcases List.mem_append.mp hm with hm | hm
              · exact absurd (hgood' t q hm) hn
              · simp at hm
                obtain ⟨rfl, rfl⟩ := hm
                exact ⟨rfl, by simp⟩
    · rename_i hge
      have : rd.val = 3 := by scalar_tac
      simp only [WP.spec_ok]
      exact ⟨hserved, fun t ht => (hout.1 t ht).1, href, by omega,
        fun t ht => (hout.1 t ht).2, hout.2⟩
  · refine ⟨by simp, by simp [gens], by simp [served], ⟨?_, ?_⟩, ?_, ?_⟩
    · intro t ht; cases ht
    · intro x hx; cases hx; left; rfl
    · intro t q hm; simp at hm
    · intro _ t q hm; simp at hm

end Proofs
