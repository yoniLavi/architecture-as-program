/-
The proof of FetchFeeds' statement. Checked by `../../gate/check.sh`.
-/
import Proofs.Text

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

theorem url_clone_spec (v : alloc.vec.Vec Std.U32) :
    alloc.vec.CloneVec.clone core.clone.CloneU32 v ⦃ r => r = v ⦄ := by
  unfold alloc.vec.CloneVec.clone
  apply WP.spec_bind (Slice.clone_spec (fun x _ => rfl))
  intro s hs
  subst hs
  simp

theorem fetching_spec {H : Type} (inst : Fetcher H) (st : H × List Statements.Fetched)
    (url : alloc.vec.Vec Std.U32)
    (ans : core.result.Result (alloc.vec.Vec Std.U32) (alloc.vec.Vec Std.U32)) (h' : H)
    (hr : inst.fetch st.1 url = ok (ans, h')) :
    (Statements.fetching inst).fetch st url
      ⦃ r => r = (ans, (h', st.2 ++ [(url.val, ans)])) ⦄ := by
  simp [Statements.fetching, hr]

/-- After `j` URLs: the log holds those, in order; what is filed is what the log says; and
no more is filed than was asked, which keeps each list within a machine word. -/
def FFInv (urls : List (alloc.vec.Vec Std.U32)) (log : List Statements.Fetched)
    (documents : List Document) (failures : List Failure) (j : Nat) : Prop :=
  j ≤ urls.length ∧ documents.length ≤ j ∧ failures.length ≤ j ∧
  log.map (·.1) = (urls.take j).map (·.val) ∧
  documents.map (fun d => (d.url.val, d.body.val)) = Statements.bodies log ∧
  failures.map (fun f => (f.url.val, f.error.val)) = Statements.errors log

theorem fetch_feeds_loop_spec {H : Type} (inst : Fetcher H) (host : H)
    (urls : alloc.vec.Vec (alloc.vec.Vec Std.U32))
    (hfetch : ∀ h u, ∃ res, inst.fetch h u = ok res) :
    fetch_feeds_loop (Statements.fetching inst) (host, []) urls (alloc.vec.Vec.new Document)
      (alloc.vec.Vec.new Failure) 0#usize ⦃ r =>
      FFInv urls.val r.1.2 r.2.1.val r.2.2.val urls.val.length ⦄ := by
  unfold fetch_feeds_loop
  apply loop.spec_decr_nat
    (measure := fun (s : (H × List Statements.Fetched) × alloc.vec.Vec Document ×
      alloc.vec.Vec Failure × Std.Usize) => urls.val.length - s.2.2.2.val)
    (inv := fun s => FFInv urls.val s.1.2 s.2.1.val s.2.2.1.val s.2.2.2.val)
  · rintro ⟨⟨h, log⟩, documents, failures, j⟩ ⟨hj, hdl, hfl, hlog, hdocs, hfails⟩
    simp only at hj hdl hfl hlog hdocs hfails
    dsimp only
    unfold fetch_feeds_loop.body
    dsimp only
    split
    · have hlt : j.val < urls.val.length := by scalar_tac
      have htake := List.take_succ_eq_append_getElem hlt
      step*
      obtain ⟨⟨ans, h'⟩, hr⟩ := hfetch h v
      step with fetching_spec inst (h, log) v ans h' hr as ⟨r, hr'⟩
      subst hr'
      rename_i heq
      subst heq
      cases r with
      | Ok body =>
        dsimp only
        step with url_clone_spec as ⟨v1, hv1⟩
        subst hv1
        have hpush : documents.val.length < Usize.max := by scalar_tac
        step*
        refine ⟨⟨by scalar_tac, ?_, by scalar_tac, ?_, ?_, ?_⟩, by scalar_tac⟩
        · simp_all
        · rw [i2_post, htake, List.map_append, List.map_append, hlog, ← v_post]; rfl
        · simp_all [Statements.bodies]
        · simp_all [Statements.errors]
      | Err error =>
        dsimp only
        step with url_clone_spec as ⟨v1, hv1⟩
        subst hv1
        have hpush : failures.val.length < Usize.max := by scalar_tac
        step*
        refine ⟨⟨by scalar_tac, by scalar_tac, ?_, ?_, ?_, ?_⟩, by scalar_tac⟩
        · simp_all
        · rw [i2_post, htake, List.map_append, List.map_append, hlog, ← v_post]; rfl
        · simp_all [Statements.bodies]
        · simp_all [Statements.errors]
    · have hjl : j.val = urls.val.length := by scalar_tac
      simp only [WP.spec_ok]
      rw [← hjl]
      exact ⟨hj, hdl, hfl, hlog, hdocs, hfails⟩
  · simp [FFInv, Statements.bodies, Statements.errors]

theorem fetch_feeds_holds : Statements.fetch_feeds_spec := by
  intro H inst host urls hfetch
  unfold fetch_feeds
  apply WP.spec_bind (fetch_feeds_loop_spec inst host urls hfetch)
  rintro ⟨⟨h, log⟩, documents, failures⟩ ⟨_, _, _, hlog, hdocs, hfails⟩
  simp only at hlog hdocs hfails
  rw [List.take_length] at hlog
  step*

end Proofs
