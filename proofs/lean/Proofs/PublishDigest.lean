/-
The proof of PublishDigest's statement. Checked by `../../gate/check.sh`.
-/
import Proofs.Text

open Aeneas Aeneas.Std Result
open cores

namespace Proofs
namespace Publish

/-! ## One field on one line -/

theorem is_gap_spec (c : Std.U32) : is_gap c ⦃ b => b = Statements.is_gap c.val ⦄ := by
  unfold is_gap Statements.is_gap
  step*

theorem round_spec (c : Std.U32) : round_bracket c ⦃ r => r = Statements.round c ⦄ := by
  unfold round_bracket Statements.round
  split <;> (try split) <;> simp_all

/-- `flat`'s loop is the statement's fold; a space held back is counted against the
input read, so its pushes never overflow. -/
theorem flat_spec (text : alloc.vec.Vec Std.U32) :
    flat text ⦃ r => r.val = Statements.flat text.val ⦄ := by
  unfold flat flat_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec Std.U32 × Bool × Std.Usize) =>
      text.val.length - s.2.2.val)
    (inv := fun s => s.2.2.val ≤ text.val.length ∧
      s.1.val.length + (if s.2.1 then 1 else 0) ≤ s.2.2.val ∧
      (s.1.val, s.2.1) = (text.val.take s.2.2.val).foldl Statements.flat_step ([], false))
  · rintro ⟨out, pending, i⟩ ⟨hi, hlen, heq⟩
    simp only at hi hlen heq
    dsimp only
    unfold flat_loop.body
    dsimp only
    split
    · have hlt : i.val < text.val.length := by scalar_tac
      step as ⟨c, hc⟩
      step with is_gap_spec as ⟨b, hb⟩
      have hnext : (text.val.take (i.val + 1)).foldl Statements.flat_step ([], false) =
          Statements.flat_step (out.val, pending) c := by
        rw [List.take_succ_eq_append_getElem hlt, List.foldl_append, ← heq, hc]; rfl
      split
      · rename_i hg
        have hg' : Statements.is_gap c.val = true := by rw [← hb]; exact hg
        split
        · rename_i hpos
          have hne : out.val ≠ [] := by intro h; simp [h] at hpos
          step as ⟨i2, hi2⟩
          have h1 : out.val.length ≤ i.val := by split at hlen <;> omega
          refine ⟨by scalar_tac, by simp; omega, ?_, by scalar_tac⟩
          rw [hi2, hnext]; simp [Statements.flat_step, hg', hne]
        · rename_i hpos
          have he : out.val = [] := by
            apply List.eq_nil_of_length_eq_zero; scalar_tac
          step as ⟨i2, hi2⟩
          refine ⟨by scalar_tac, by omega, ?_, by scalar_tac⟩
          rw [hi2, hnext]; simp [Statements.flat_step, hg', he]
      · rename_i hg
        have hg' : Statements.is_gap c.val = false := by rw [← hb]; simpa using hg
        split
        · rename_i hp
          have h1 : out.val.length + 1 ≤ i.val := by simpa [hp] using hlen
          step as ⟨o3, ho3⟩
          have h3 : o3.val.length < Usize.max := by simp [ho3]; scalar_tac
          step with round_spec as ⟨d, hd⟩
          step as ⟨o4, ho4⟩
          step as ⟨i2, hi2⟩
          refine ⟨by scalar_tac, by simp [ho4, ho3]; omega, ?_, by scalar_tac⟩
          rw [hi2, hnext]; simp [Statements.flat_step, hg', hp, ho4, ho3, hd]
        · rename_i hp
          have h1 : out.val.length ≤ i.val := by simpa [hp] using hlen
          step with round_spec as ⟨d, hd⟩
          step as ⟨o4, ho4⟩
          step as ⟨i2, hi2⟩
          refine ⟨by scalar_tac, by simp [ho4, hp]; omega, ?_, by scalar_tac⟩
          rw [hi2, hnext]; simp [Statements.flat_step, hg', hp, ho4, hd]
    · have hl : i.val = text.val.length := by scalar_tac
      simp only [WP.spec_ok]
      rw [hl, List.take_length] at heq
      simp [Statements.flat, ← heq]
  · simp

/-! ## One entry -/

theorem push_title_spec (out title : alloc.vec.Vec Std.U32)
    (h : out.val.length + (Statements.title title.val).length ≤ Usize.max) :
    push_title out title ⦃ r => r.val = out.val ++ Statements.title title.val ⦄ := by
  unfold push_title
  step with flat_spec as ⟨t, ht⟩
  unfold Statements.title at h ⊢
  split
  · rename_i he
    have hn : Statements.flat title.val = [] := by
      rw [← ht]; apply List.eq_nil_of_length_eq_zero; scalar_tac
    rw [ite_eq_left hn] at h ⊢
    step as ⟨s, s_post⟩
    have hs : s.val = [0x28#u32, 0x75#u32, 0x6e#u32, 0x74#u32, 0x69#u32, 0x74#u32, 0x6c#u32,
        0x65#u32, 0x64#u32, 0x29#u32] := by subst s_post; rfl
    rw [← hs] at h ⊢
    exact push_word_spec out s h
  · rename_i he
    have hn : Statements.flat title.val ≠ [] := by
      rw [← ht]; intro h0; simp [h0] at he
    rw [ite_eq_right hn, ← ht] at h ⊢
    exact push_all_spec out t h

theorem push_category_spec (out : alloc.vec.Vec Std.U32) (c : Category)
    (h : out.val.length + (Statements.category_name c).length ≤ Usize.max) :
    push_category out c ⦃ r => r.val = out.val ++ Statements.category_name c ⦄ := by
  unfold push_category
  cases c
  all_goals
    dsimp only
    step as ⟨s, s_post⟩
    subst s_post
    exact push_word_spec out _ h

/-- An entry's title, linked if there is a link. -/
def head (e : Verdict) : List Std.U32 :=
  if Statements.flat e.link.val = [] then Statements.title e.title.val
  else [0x5b#u32] ++ Statements.title e.title.val ++ [0x5d#u32, 0x28#u32] ++
    Statements.flat e.link.val ++ [0x29#u32]

theorem entry_eq (e : Verdict) : Statements.entry e =
    [0x2d#u32, 0x20#u32] ++ head e ++ [0x20#u32, 0x2014#u32, 0x20#u32] ++
    Statements.flat e.summary.val ++ [0x20#u32, 0x28#u32] ++
    Statements.category_name e.category ++ [0x29#u32, 0xa#u32] := rfl

theorem push_entry_spec (out : alloc.vec.Vec Std.U32) (e : Verdict)
    (h : out.val.length + (Statements.entry e).length ≤ Usize.max) :
    push_entry out e ⦃ r => r.val = out.val ++ Statements.entry e ⦄ := by
  rw [entry_eq] at h ⊢
  simp only [List.length_append, List.length_cons, List.length_nil] at h
  unfold push_entry
  step as ⟨s, s_post⟩
  have hs : s.val = [0x2d#u32, 0x20#u32] := by subst s_post; rfl
  step with push_word_spec as ⟨o1, h1⟩
  step with flat_spec as ⟨link, hlink⟩
  have hl1 : o1.val.length = out.val.length + 2 := by simp [h1, hs]
  have hhead : (if alloc.vec.Vec.len link = 0#usize then push_title o1 e.title
      else do
        let s1 ← lift (Array.to_slice (Array.make 1#usize [ 91#u32 ]))
        let out3 ← push_word o1 s1
        let out4 ← push_title out3 e.title
        let s2 ← lift (Array.to_slice (Array.make 2#usize [ 93#u32, 40#u32 ]))
        let out5 ← push_word out4 s2
        let out6 ← push_all out5 link
        let s3 ← lift (Array.to_slice (Array.make 1#usize [ 41#u32 ]))
        push_word out6 s3) ⦃ r => r.val = o1.val ++ head e ⦄ := by
    unfold head at h ⊢
    split
    · have hn : Statements.flat e.link.val = [] := by
        rw [← hlink]; apply List.eq_nil_of_length_eq_zero; scalar_tac
      rw [ite_eq_left hn] at h ⊢
      exact push_title_spec o1 e.title (by omega)
    · rename_i he
      have hn : Statements.flat e.link.val ≠ [] := by
        rw [← hlink]; intro h0; simp [h0] at he
      rw [ite_eq_right hn, ← hlink] at h ⊢
      simp only [List.length_append, List.length_cons, List.length_nil] at h
      step as ⟨s1, s1_post⟩
      have hs1 : s1.val = [0x5b#u32] := by subst s1_post; rfl
      step with push_word_spec as ⟨o3, h3⟩
      have hl3 : o3.val.length = o1.val.length + 1 := by simp [h3, hs1]
      step with push_title_spec as ⟨o4, h4⟩
      have hl4 := congrArg List.length h4
      rw [List.length_append] at hl4
      step as ⟨s2, s2_post⟩
      have hs2 : s2.val = [0x5d#u32, 0x28#u32] := by subst s2_post; rfl
      step with push_word_spec as ⟨o5, h5⟩
      have hl5 : o5.val.length = o4.val.length + 2 := by simp [h5, hs2]
      step with push_all_spec as ⟨o6, h6⟩
      have hl6 : o6.val.length = o5.val.length + link.val.length := by simp [h6]
      step as ⟨s3, s3_post⟩
      have hs3 : s3.val = [0x29#u32] := by subst s3_post; rfl
      apply WP.spec_mono (push_word_spec o6 s3 (by simp [hs3]; omega))
      intro r hr
      rw [hr, h6, h5, h4, h3, hs1, hs2, hs3]; simp
  apply WP.spec_bind hhead
  intro o2 h2
  have hl2 : o2.val.length = o1.val.length + (head e).length := by simp [h2]
  step as ⟨s1, s1_post⟩
  have hs1 : s1.val = [0x20#u32, 0x2014#u32, 0x20#u32] := by subst s1_post; rfl
  step with push_word_spec as ⟨o3, h3⟩
  have hl3 : o3.val.length = o2.val.length + 3 := by simp [h3, hs1]
  step with flat_spec as ⟨summary, hsum⟩
  rw [← hsum] at h
  step with push_all_spec as ⟨o4, h4⟩
  have hl4 : o4.val.length = o3.val.length + summary.val.length := by simp [h4]
  step as ⟨s2, s2_post⟩
  have hs2 : s2.val = [0x20#u32, 0x28#u32] := by subst s2_post; rfl
  step with push_word_spec as ⟨o5, h5⟩
  have hl5 : o5.val.length = o4.val.length + 2 := by simp [h5, hs2]
  step with push_category_spec as ⟨o6, h6⟩
  have hl6 : o6.val.length = o5.val.length + (Statements.category_name e.category).length := by
    simp [h6]
  step as ⟨s3, s3_post⟩
  have hs3 : s3.val = [0x29#u32, 0xa#u32] := by subst s3_post; rfl
  apply WP.spec_mono (push_word_spec o6 s3 (by simp [hs3]; omega))
  intro r hr
  rw [hr, h6, h5, h4, h3, h2, h1, hs, hs1, hs2, hs3, hsum]; simp

/-! ## A section -/

theorem listed_spec (e : Verdict) (must : Bool) :
    listed e.importance must ⦃ b => b = Statements.listed must e ⦄ := by
  unfold listed Statements.listed
  cases e.importance <;> cases must <;> simp

theorem push_heading_spec (out : alloc.vec.Vec Std.U32) (must : Bool)
    (h : out.val.length + (Statements.heading must).length ≤ Usize.max) :
    push_heading out must ⦃ r => r.val = out.val ++ Statements.heading must ⦄ := by
  unfold push_heading
  cases must
  all_goals
    simp only [Bool.false_eq_true, ite_true, ite_false]
    step as ⟨s, s_post⟩
    subst s_post
    exact push_word_spec out _ h

/-- One entry more: nothing if it is not listed, else the heading if it is the first,
and its line. -/
theorem part_snoc (must : Bool) (es : List Verdict) (e : Verdict) :
    Statements.part must (es ++ [e]) = Statements.part must es ++
      (if Statements.listed must e then
        (if es.filter (Statements.listed must) = [] then Statements.heading must else []) ++
          Statements.entry e
       else []) := by
  unfold Statements.part
  by_cases hl : Statements.listed must e = true
  · by_cases hn : es.filter (Statements.listed must) = []
    · simp [List.filter_append, hl, hn]
    · simp [List.filter_append, hl, hn]
  · simp [List.filter_append, hl]

theorem part_prefix (must : Bool) (a b : List Verdict) :
    (Statements.part must a).length ≤ (Statements.part must (a ++ b)).length := by
  induction b generalizing a with
  | nil => simp
  | cons e b ih =>
    have h1 := ih (a ++ [e])
    rw [part_snoc] at h1
    simp only [List.length_append] at h1
    have : a ++ e :: b = a ++ [e] ++ b := by simp
    rw [this]; omega

theorem push_section_spec (out : alloc.vec.Vec Std.U32) (es : alloc.vec.Vec Verdict)
    (must : Bool) (h : out.val.length + (Statements.part must es.val).length ≤ Usize.max) :
    push_section out es must ⦃ r => r.val = out.val ++ Statements.part must es.val ⦄ := by
  unfold push_section push_section_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec Std.U32 × Bool × Std.Usize) =>
      es.val.length - s.2.2.val)
    (inv := fun s => s.2.2.val ≤ es.val.length ∧
      s.1.val = out.val ++ Statements.part must (es.val.take s.2.2.val) ∧
      (s.2.1 = false ↔ (es.val.take s.2.2.val).filter (Statements.listed must) = []))
  · rintro ⟨o, begun, i⟩ ⟨hi, ho, hb⟩
    simp only at hi ho hb
    dsimp only
    unfold push_section_loop.body
    dsimp only
    split
    · have hlt : i.val < es.val.length := by scalar_tac
      step as ⟨e, he⟩
      step with listed_spec as ⟨b, hbl⟩
      have htake : es.val.take (i.val + 1) = es.val.take i.val ++ [e] := by
        rw [List.take_succ_eq_append_getElem hlt, he]
      have hroom := part_prefix must (es.val.take (i.val + 1)) (es.val.drop (i.val + 1))
      rw [List.take_append_drop] at hroom
      have hsnoc := part_snoc must (es.val.take i.val) e
      rw [← htake] at hsnoc
      have hol := congrArg List.length ho
      have hsl := congrArg List.length hsnoc
      simp only [List.length_append] at hol hsl
      split
      · rename_i hbt
        have hle : Statements.listed must e = true := by rw [← hbl]; exact hbt
        rw [ite_eq_left hle] at hsnoc hsl
        split
        · rename_i hbg
          have hne : (es.val.take i.val).filter (Statements.listed must) ≠ [] := by
            intro h0; rw [hb.mpr h0] at hbg; exact absurd hbg (by simp)
          rw [ite_eq_right hne] at hsnoc hsl
          simp only [List.nil_append] at hsnoc hsl
          step with push_entry_spec as ⟨o3, h3⟩
          step as ⟨i2, hi2⟩
          refine ⟨by scalar_tac, ?_, ?_, by scalar_tac⟩
          · rw [h3, ho, hi2, hsnoc, List.append_assoc]
          · rw [hi2, htake]; simp [List.filter_append, hle, hbg]
        · rename_i hbg
          have hn := hb.mp (by simpa using hbg)
          rw [ite_eq_left hn] at hsnoc hsl
          simp only [List.length_append] at hsl
          step with push_heading_spec as ⟨o2, h2⟩
          have hl2 := congrArg List.length h2
          rw [List.length_append] at hl2
          step with push_entry_spec as ⟨o3, h3⟩
          step as ⟨i2, hi2⟩
          refine ⟨by scalar_tac, ?_, ?_, by scalar_tac⟩
          · rw [h3, h2, ho, hi2, hsnoc]; simp
          · rw [hi2, htake]; simp [List.filter_append, hle]
      · rename_i hbf
        have hle : ¬ Statements.listed must e = true := by rw [← hbl]; exact hbf
        rw [ite_eq_right hle, List.append_nil] at hsnoc
        step as ⟨i2, hi2⟩
        refine ⟨by rw [hi2]; exact hlt, ?_, ?_, by rw [hi2]; omega⟩
        · rw [ho, hi2, hsnoc]
        · have hnone : [e].filter (Statements.listed must) = [] := by simp [hle]
          rw [hi2, htake, List.filter_append, hnone, List.append_nil]; exact hb
    · have hl : i.val = es.val.length := by scalar_tac
      simp only [WP.spec_ok]
      rw [ho, hl, List.take_length]
  · simp [Statements.part]

/-! ## The page -/

theorem render_spec (d : Digest)
    (h : (Statements.page d.date.val d.overview.val d.entries.val).length ≤ Usize.max) :
    render d ⦃ r => r.val = Statements.page d.date.val d.overview.val d.entries.val ⦄ := by
  unfold Statements.page at h ⊢
  simp only [List.length_append, List.length_cons, List.length_nil] at h
  unfold render
  step as ⟨s, s_post⟩
  have hs : s.val = [0x23#u32, 0x20#u32, 0x46#u32, 0x65#u32, 0x65#u32, 0x64#u32, 0x20#u32,
    0x64#u32, 0x69#u32, 0x67#u32, 0x65#u32, 0x73#u32, 0x74#u32, 0x20#u32, 0x2014#u32,
    0x20#u32] := by subst s_post; rfl
  have hsl : s.val.length = 16 := by rw [hs]; rfl
  step with push_word_spec as ⟨o, ho⟩
  have hol : o.val.length = 16 := by simp [ho, hs]
  step with flat_spec as ⟨date, hdate⟩
  rw [← hdate] at h
  step with push_all_spec as ⟨o1, h1⟩
  have hl1 : o1.val.length = o.val.length + date.val.length := by simp [h1]
  step as ⟨s1, s1_post⟩
  have hs1 : s1.val = [0xA#u32, 0xA#u32] := by subst s1_post; rfl
  step with push_word_spec as ⟨o2, h2⟩
  have hl2 : o2.val.length = o1.val.length + 2 := by simp [h2, hs1]
  step with flat_spec as ⟨overview, hov⟩
  rw [← hov] at h
  step with push_all_spec as ⟨o3, h3⟩
  have hl3 : o3.val.length = o2.val.length + overview.val.length := by simp [h3]
  step as ⟨s2, s2_post⟩
  have hs2 : s2.val = [0xA#u32] := by subst s2_post; rfl
  step with push_word_spec as ⟨o4, h4⟩
  have hl4 : o4.val.length = o3.val.length + 1 := by simp [h4, hs2]
  step with push_section_spec as ⟨o5, h5⟩
  have hl5 := congrArg List.length h5
  rw [List.length_append] at hl5
  apply WP.spec_mono (push_section_spec o5 d.entries false (by omega))
  intro r hr
  rw [hr, h5, h4, h3, h2, h1, ho, hs, hs1, hs2, hdate, hov]; simp

/-! ## No field adds a line -/

theorem breaks_append (a b : List Std.U32) :
    Statements.breaks (a ++ b) = Statements.breaks a + Statements.breaks b := by
  simp [Statements.breaks, List.countP_append]

theorem gap_of_break (n : Nat) (h : Statements.is_break n = true) :
    Statements.is_gap n = true := by
  simp only [Statements.is_break, Statements.is_gap, Bool.or_eq_true, Bool.and_eq_true,
    decide_eq_true_eq, beq_iff_eq] at h ⊢
  omega

theorem round_no_break (c : Std.U32) (h : Statements.is_gap c.val = false) :
    Statements.is_break (Statements.round c).val = false := by
  unfold Statements.round
  split
  · decide
  · split
    · decide
    · cases hb : Statements.is_break c.val
      · rfl
      · rw [gap_of_break _ hb] at h; exact absurd h (by simp)

theorem flat_no_break (text : List Std.U32) : Statements.breaks (Statements.flat text) = 0 := by
  suffices ∀ (s : List Std.U32 × Bool), Statements.breaks s.1 = 0 →
      Statements.breaks (text.foldl Statements.flat_step s).1 = 0 from this _ rfl
  induction text with
  | nil => intro s h; exact h
  | cons c t ih =>
    intro s h
    rw [List.foldl_cons]
    apply ih
    unfold Statements.flat_step
    cases hg : Statements.is_gap c.val
    · have hr := round_no_break c hg
      have h1 : Statements.breaks [Statements.round c] = 0 := by
        simp [Statements.breaks, hr]
      have h2 : Statements.breaks (if s.2 then [0x20#u32] else []) = 0 := by
        split <;> rfl
      simp only [Bool.false_eq_true, ite_false, breaks_append, h, h1, h2]
    · simpa using h

theorem title_no_break (text : List Std.U32) :
    Statements.breaks (Statements.title text) = 0 := by
  unfold Statements.title
  split
  · rfl
  · exact flat_no_break text

theorem entry_breaks (e : Verdict) : Statements.breaks (Statements.entry e) = 1 := by
  have hh : Statements.breaks (head e) = 0 := by
    unfold head
    split
    · exact title_no_break _
    · simp only [breaks_append, title_no_break, flat_no_break]; rfl
  have hc : Statements.breaks (Statements.category_name e.category) = 0 := by
    cases e.category <;> rfl
  rw [entry_eq]
  simp only [breaks_append, hh, hc, flat_no_break]; rfl

theorem part_breaks_eq (must : Bool) (es : List Verdict) :
    Statements.breaks (Statements.part must es) =
      Statements.part_breaks (es.countP (Statements.listed must)) := by
  have hf : ∀ l : List Verdict, Statements.breaks (l.flatMap Statements.entry) = l.length := by
    intro l
    induction l with
    | nil => rfl
    | cons e l ih =>
      rw [List.flatMap_cons, breaks_append, entry_breaks, ih, List.length_cons]; omega
  have hh : Statements.breaks (Statements.heading must) = 3 := by cases must <;> rfl
  rw [List.countP_eq_length_filter]
  unfold Statements.part Statements.part_breaks
  by_cases hn : es.filter (Statements.listed must) = []
  · simp [hn, Statements.breaks]
  · have : (es.filter (Statements.listed must)).length ≠ 0 := by
      intro h; exact hn (List.eq_nil_of_length_eq_zero h)
    rw [ite_eq_right hn, ite_eq_right this, breaks_append, hh, hf]

theorem page_breaks (date overview : List Std.U32) (es : List Verdict) :
    Statements.breaks (Statements.page date overview es) = 3 +
      Statements.part_breaks (es.countP (Statements.listed true)) +
      Statements.part_breaks (es.countP (Statements.listed false)) := by
  unfold Statements.page
  simp only [breaks_append, flat_no_break, part_breaks_eq]
  rfl

end Publish

theorem publish_digest_holds : Statements.publish_digest_spec := by
  intro H inst host composed hnotify hfit
  unfold publish_digest
  dsimp only
  split
  · have hn : composed.entries.val = [] := by
      apply List.eq_nil_of_length_eq_zero; scalar_tac
    simp [hn]
  · rename_i he
    have hn : composed.entries.val ≠ [] := by intro h0; simp [h0] at he
    step with Publish.render_spec composed hfit as ⟨message, hm⟩
    obtain ⟨⟨b, h'⟩, hr⟩ := hnotify host message
    have hrun : (Statements.noticing inst).notify (host, []) message =
        ok (b, (h', [message.val])) := by simp [Statements.noticing, hr]
    rw [hrun]
    simp [hn, hm, Publish.page_breaks]

end Proofs
