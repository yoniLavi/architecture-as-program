/-
Proofs of the 1.8 probe's statements (SendMoney, ComposeDigest) and the lemmas on text
the other proofs share. Checked by `../../gate/check.sh`.
-/
import Statements

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

/-! ## SendMoney -/

/-- SendMoney's statement as the 1.8 probe first proved it (before P1.2 generated it):
the whole payment log, and the bank's answer returned. -/
def send_money_exact : Prop :=
  ∀ {H : Type} (inst : Payments H) (host : H) (order : Order),
    (∀ h r a s d, ∃ res, inst.send h r a s d = ok res) →
    send_money (Statements.logging inst) (host, []) order ⦃ out =>
      out.2.2 = [(order.recipient.val, order.amount, order.subject.val, order.date.val)] ∧
      inst.send host order.recipient order.amount order.subject order.date
        = ok (out.1, out.2.1) ⦄

theorem send_money_exact_holds : send_money_exact := by
  intro H inst host order hsend
  obtain ⟨⟨res, h'⟩, hres⟩ := hsend host order.recipient order.amount order.subject order.date
  simp [send_money, Statements.logging, hres]

/-- The generated statement follows from the exact one. -/
theorem send_money_holds : Statements.send_money_spec := by
  intro H inst host order hsend
  apply WP.spec_mono (send_money_exact_holds inst host order hsend)
  rintro ⟨r, h', log⟩ ⟨hlog, hret⟩
  simp only at hlog hret
  subst hlog
  simp [hret]

/-! ## push_word, push_all -/

theorem push_word_spec (out : alloc.vec.Vec Std.U32) (xs : Slice Std.U32)
    (h : out.val.length + xs.val.length ≤ Usize.max) :
    push_word out xs ⦃ r => r.val = out.val ++ xs.val ⦄ := by
  unfold push_word push_word_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec Std.U32 × Std.Usize) => xs.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ xs.val.length ∧ s.1.val = out.val ++ xs.val.take s.2.val)
  · rintro ⟨o, k⟩ ⟨hk, ho⟩
    simp only at hk ho
    dsimp only
    unfold push_word_loop.body
    dsimp only
    split
    · have hlt : k.val < xs.val.length := by scalar_tac
      have hol : o.val.length = out.val.length + k.val := by
        rw [ho, List.length_append, List.length_take]; omega
      have hpush : o.val.length < Usize.max := by omega
      step*
      refine ⟨by scalar_tac, ?_, by scalar_tac⟩
      simp only [out1_post, ho, i3_post, List.take_succ_eq_append_getElem hlt, i2_post,
        List.append_assoc]
    · have : k.val = xs.val.length := by scalar_tac
      simp only [WP.spec_ok]
      rw [ho, this, List.take_length]
  · simp

theorem push_all_spec (out : alloc.vec.Vec Std.U32) (xs : alloc.vec.Vec Std.U32)
    (h : out.val.length + xs.val.length ≤ Usize.max) :
    push_all out xs ⦃ r => r.val = out.val ++ xs.val ⦄ := by
  unfold push_all push_all_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec Std.U32 × Std.Usize) => xs.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ xs.val.length ∧ s.1.val = out.val ++ xs.val.take s.2.val)
  · rintro ⟨o, k⟩ ⟨hk, ho⟩
    simp only at hk ho
    dsimp only
    unfold push_all_loop.body
    dsimp only
    split
    · have hlt : k.val < xs.val.length := by scalar_tac
      have hol : o.val.length = out.val.length + k.val := by
        rw [ho, List.length_append, List.length_take]; omega
      have hpush : o.val.length < Usize.max := by omega
      step*
      refine ⟨by scalar_tac, ?_, by scalar_tac⟩
      simp only [out1_post, ho, i3_post, List.take_succ_eq_append_getElem hlt, i2_post,
        List.append_assoc]
    · have : k.val = xs.val.length := by scalar_tac
      simp only [WP.spec_ok]
      rw [ho, this, List.take_length]
  · simp

theorem push_category_spec (out : alloc.vec.Vec Std.U32) (c : Category)
    (h : out.val.length + 10 ≤ Usize.max) :
    push_category out c ⦃ r => r.val.length ≤ out.val.length + 10 ⦄ := by
  unfold push_category
  cases c <;> dsimp only <;> step*
  all_goals
    have hs : s.val.length ≤ 10 := by subst s_post; simp [Array.make]
    apply WP.spec_mono (push_word_spec out s (by omega))
    intro r hr
    rw [hr, List.length_append]
    omega

/-! ## The prompt -/

/-- The budget the statement grants each entry's line. -/
def budget (e : Verdict) : Nat := e.title.val.length + e.summary.val.length + 18

theorem take_sum_le (l : List Nat) (j : Nat) : (l.take j).sum ≤ l.sum := by
  conv => rhs; rw [← List.take_append_drop j l]
  rw [List.sum_append]; omega

theorem take_succ_sum (l : List Verdict) (i : Nat) (h : i < l.length) :
    ((l.map budget).take (i + 1)).sum = ((l.map budget).take i).sum + budget l[i] := by
  rw [List.take_succ_eq_append_getElem (by simpa using h)]
  simp

theorem newline_spec (o : alloc.vec.Vec Std.U32) (k : Std.Usize)
    (h : o.val.length < Usize.max) :
    (if k > 0#usize then alloc.vec.Vec.push o 10#u32 else ok o) ⦃ r =>
      r.val.length ≤ o.val.length + 1 ⦄ := by
  split
  · step*
    simp [r_post]
  · simp

theorem lines_spec (entries : alloc.vec.Vec Verdict)
    (hfit : Statements.prompt_fits entries.val) :
    lines entries ⦃ _ => True ⦄ := by
  have hT : (entries.val.map budget).sum ≤ Usize.max := hfit
  unfold lines lines_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec Std.U32 × Std.Usize) => entries.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ entries.val.length ∧
      s.1.val.length ≤ ((entries.val.map budget).take s.2.val).sum)
  · rintro ⟨o, k⟩ ⟨hk, ho⟩
    simp only at hk ho
    dsimp only
    unfold lines_loop.body
    dsimp only
    split
    · have hlt : k.val < entries.val.length := by scalar_tac
      have hS := take_succ_sum entries.val k.val hlt
      have hle := take_sum_le (entries.val.map budget) (k.val + 1)
      have hb : budget entries.val[k.val] =
          entries.val[k.val].title.val.length + entries.val[k.val].summary.val.length + 18 := rfl
      step with newline_spec as ⟨o1, h1⟩
      step as ⟨e, he⟩
      subst he
      step as ⟨s, s_post⟩
      have hs : s.val.length = 3 := by subst s_post; simp [Array.make]
      step with push_word_spec as ⟨o2, h2⟩
      step with push_category_spec as ⟨o3, h3⟩
      step as ⟨s1, s1_post⟩
      have hs1 : s1.val.length = 2 := by subst s1_post; simp [Array.make]
      step with push_word_spec as ⟨o4, h4⟩
      step with push_all_spec as ⟨o5, h5⟩
      step as ⟨s2, s2_post⟩
      have hs2 : s2.val.length = 2 := by subst s2_post; simp [Array.make]
      step with push_word_spec as ⟨o6, h6⟩
      step with push_all_spec as ⟨o7, h7⟩
      step as ⟨i2, i2_post⟩
      refine ⟨by scalar_tac, ?_, by scalar_tac⟩
      rw [i2_post, hS]
      have h2' := congrArg List.length h2
      simp only [List.length_append] at h2'
      rw [h7, List.length_append, h6, List.length_append, h5, List.length_append, h4,
        List.length_append]
      omega
    · simp
  · simp
/-! ## one_line -/

/-- The line breaks the statement forbids. -/
abbrev LB : List Nat := [0x0A, 0x0B, 0x0C, 0x0D, 0x85, 0x2028, 0x2029]

theorem is_space_spec (c : Std.U32) :
    is_space c ⦃ b => b = false → c.val ∉ LB ⦄ := by
  unfold is_space
  step*
  all_goals
    intro _
    simp only [LB, List.mem_cons, List.not_mem_nil, or_false, not_or]
    refine ⟨?_, ?_, ?_, ?_, ?_, ?_, ?_⟩ <;> scalar_tac

theorem truncate_spec (xs : alloc.vec.Vec Std.U32) (limit : Std.Usize) :
    truncate xs limit ⦃ out => out.val.length ≤ limit.val ∧ ∀ c ∈ out.val, c ∈ xs.val ⦄ := by
  unfold truncate truncate_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec Std.U32 × Std.Usize) => xs.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ xs.val.length ∧ s.1.val.length = s.2.val ∧ s.2.val ≤ limit.val ∧
      ∀ c ∈ s.1.val, c ∈ xs.val)
  · rintro ⟨out, k⟩ ⟨hk, hlen, hlim, hsub⟩
    simp only at hk hlen hlim hsub
    dsimp only
    unfold truncate_loop.body
    dsimp only
    split
    · split
      · have hlt : k.val < xs.val.length := by scalar_tac
        step*
        refine ⟨by scalar_tac, ?_, by scalar_tac, ?_, by scalar_tac⟩
        · rw [out1_post, i3_post, List.length_append, hlen]; simp
        · rw [out1_post]
          intro c hc
          rcases List.mem_append.mp hc with hc | hc
          · exact hsub c hc
          · rw [List.mem_singleton.mp hc, i2_post]; exact List.getElem_mem hlt
      · simp only [WP.spec_ok]
        exact ⟨by scalar_tac, hsub⟩
    · simp only [WP.spec_ok]
      exact ⟨by scalar_tac, hsub⟩
  · simp

/-- The invariant of `one_line`'s loop over `(out, pending_space, j)`: a pending space
is counted against the input read so far, so the two pushes never overflow. -/
def OLInv (n : Nat) (out : List Std.U32) (pending : Bool) (j : Nat) : Prop :=
  j ≤ n ∧ out.length + (if pending then 1 else 0) ≤ j ∧ ∀ c ∈ out, c.val ∉ LB

/-- What `one_line` keeps: every code point is a space or one of the text's. -/
def FromText (text out : List Std.U32) : Prop := ∀ c ∈ out, c.val = 0x20 ∨ c ∈ text

theorem one_line_loop_spec (text : alloc.vec.Vec Std.U32) :
    one_line_loop text (alloc.vec.Vec.new Std.U32) false 0#usize ⦃ out =>
      (∀ c ∈ out.val, c.val ∉ LB) ∧ FromText text.val out.val ⦄ := by
  unfold one_line_loop
  apply loop.spec_decr_nat
    (measure := fun (s : alloc.vec.Vec Std.U32 × Bool × Std.Usize) => text.val.length - s.2.2.val)
    (inv := fun s => OLInv text.val.length s.1.val s.2.1 s.2.2.val ∧ FromText text.val s.1.val)
  · rintro ⟨out, pending, j⟩ ⟨⟨hj, hlen, hnl⟩, hft⟩
    simp only at hj hlen hnl hft
    dsimp only
    unfold one_line_loop.body
    dsimp only
    split
    · have hlt : j.val < text.val.length := by scalar_tac
      step*
      step with is_space_spec as ⟨b, hb⟩
      split
      · split
        · step*
          have h1 : out.val.length ≤ j.val := by
            split at hlen
            · scalar_tac
            · scalar_tac
          refine ⟨⟨by scalar_tac, ?_, hnl⟩, hft, by scalar_tac⟩
          simp only [ite_true]
          scalar_tac
        · step*
          refine ⟨⟨by scalar_tac, ?_, hnl⟩, hft, by scalar_tac⟩
          rw [i2_post]
          exact Nat.le_succ_of_le hlen
      · rename_i hbf
        have hc : c.val ∉ LB := hb (by simpa using hbf)
        split
        · rename_i hp
          have h1 : out.val.length + 1 ≤ j.val := by simpa [hp] using hlen
          step as ⟨y, hy⟩
          step as ⟨z, hz⟩
          · simp only [hy, List.length_append, List.length_singleton]
            scalar_tac
          step as ⟨i2, i2_post⟩
          · refine ⟨⟨by scalar_tac, ?_, ?_⟩, ?_, by scalar_tac⟩
            · simp only [hz, hy, List.length_append, List.length_singleton]
              simp only [Bool.false_eq_true, ite_false]
              scalar_tac
            · intro d hd
              simp only [hz, hy, List.mem_append, List.mem_singleton] at hd
              rcases hd with (hd | hd) | hd
              · exact hnl d hd
              · rw [hd]; decide
              · rw [hd]; exact hc
            · intro d hd
              simp only [hz, hy, List.mem_append, List.mem_singleton] at hd
              rcases hd with (hd | hd) | hd
              · exact hft d hd
              · left; rw [hd]; rfl
              · right; rw [hd, c_post]; exact List.getElem_mem hlt
        · rename_i hp
          have h1 : out.val.length ≤ j.val := by simpa [hp] using hlen
          step*
          refine ⟨⟨by scalar_tac, ?_, ?_⟩, ?_, by scalar_tac⟩
          · simp only [x_post, List.length_append, List.length_singleton, hp]
            simp only [Bool.false_eq_true, ite_false]
            scalar_tac
          · intro d hd
            simp only [x_post, List.mem_append, List.mem_singleton] at hd
            rcases hd with hd | hd
            · exact hnl d hd
            · rw [hd]; exact hc
          · intro d hd
            simp only [x_post, List.mem_append, List.mem_singleton] at hd
            rcases hd with hd | hd
            · exact hft d hd
            · right; rw [hd, c_post]; exact List.getElem_mem hlt
    · simp only [WP.spec_ok]
      exact ⟨hnl, hft⟩
  · simp [OLInv, FromText]

theorem one_line_spec (reply : alloc.vec.Vec Std.U32) :
    one_line reply MAX_OVERVIEW ⦃ r => r.val.length ≤ 600 ∧ (∀ c ∈ r.val, c.val ∉ LB) ∧
      FromText reply.val r.val ⦄ := by
  unfold one_line
  step with one_line_loop_spec as ⟨out, hout, hft⟩
  apply WP.spec_mono (truncate_spec out MAX_OVERVIEW)
  rintro r ⟨hlen, hsub⟩
  have hM : MAX_OVERVIEW.val = 600 := by unfold MAX_OVERVIEW; rfl
  exact ⟨hM ▸ hlen, fun c hc => hout c (hsub c hc), fun c hc => hft c (hsub c hc)⟩

/-! ## ComposeDigest -/

/-- ComposeDigest's statement as the 1.8 probe first proved it (before P1.2 generated
it). -/
def compose_digest_exact : Prop :=
  ∀ {H : Type} (inst : Inference H) (host : H) (system : alloc.vec.Vec Std.U32)
    (selected : Selection) (info : RunInfo),
    (∀ h s p t, ∃ res, inst.infer h s p t = ok res) →
    Statements.prompt_fits selected.entries.val →
    compose_digest (Statements.counting inst) (host, []) system selected info ⦃ out =>
      out.1.date = info.date ∧
      (info.date.val.length = 10 → out.1.date.val.length = 10) ∧
      out.1.overview.val.length ≤ 600 ∧
      (∀ c ∈ out.1.overview.val, c.val ∉ [0x0A, 0x0B, 0x0C, 0x0D, 0x85, 0x2028, 0x2029]) ∧
      out.1.entries = selected.entries ∧
      out.1.considered = selected.considered ∧
      (selected.entries.val.length = 0 → out.2.2 = [] ∧ out.1.overview.val = []) ∧
      (selected.entries.val.length ≠ 0 → ∃ reply, out.2.2 = [reply] ∧
        ∀ c ∈ out.1.overview.val, c.val = 0x20 ∨ c ∈ reply) ⦄

theorem compose_digest_exact_holds : compose_digest_exact := by
  intro H inst host system selected info hinfer hfit
  unfold compose_digest
  dsimp only
  split
  · rename_i h0
    have hlen : selected.entries.val.length = 0 := by scalar_tac
    simp only [WP.spec_ok]
    simp [hlen]
  · rename_i h0
    have hne : selected.entries.val.length ≠ 0 := by
      intro h; apply h0; scalar_tac
    step with lines_spec selected.entries hfit as ⟨prompt⟩
    step*
    have hs : s.val.length = 6 := by subst s_post; simp [Array.make]
    step with push_word_spec as ⟨task, htask⟩
    obtain ⟨⟨reply, h'⟩, hr⟩ := hinfer host system prompt task
    simp only [Statements.counting, hr]
    step with one_line_spec as ⟨overview, hlen, hnl, hft⟩
    exact ⟨id, hlen, hnl, fun h => absurd h hne, fun _ => ⟨reply.val, by simp, hft⟩⟩

/-- The generated statement follows from the exact one. -/
theorem compose_digest_holds : Statements.compose_digest_spec := by
  intro H inst host system selected info hinfer hfit hdate
  apply WP.spec_mono (compose_digest_exact_holds inst host system selected info hinfer hfit)
  rintro out ⟨hd, hdl, hov, hnl, hent, hcons, h0, h1⟩
  refine ⟨?_, hdl hdate, hov, by rw [hd], by rw [hent], by rw [hcons], hnl, h0, h1⟩
  by_cases h : selected.entries.val.length = 0
  · simp [(h0 h).1]
  · obtain ⟨reply, hr, _⟩ := h1 h
    simp [hr]

end Proofs
