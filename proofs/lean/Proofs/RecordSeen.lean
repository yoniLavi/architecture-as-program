/-
The proof of RecordSeen's statement. Checked by `../../gate/check.sh`.
-/
import Proofs.Text

open Aeneas Aeneas.Std Result
open cores

namespace Proofs

/-- What the writer logs: each write's key and value. -/
abbrev Marks := List (List Std.U32 × List Std.U32)

theorem marking_spec {H : Type} (inst : SeenWriter H) (st : H × Marks)
    (k v : alloc.vec.Vec Std.U32) (h' : H) (hr : inst.put st.1 k v = ok h') :
    (Statements.marking inst).put st k v ⦃ r => r = (h', st.2 ++ [(k.val, v.val)]) ⦄ := by
  simp [Statements.marking, hr]

/-- After `j` ids, the log holds one write for each of them, in order. -/
theorem record_seen_loop_spec {H : Type} (inst : SeenWriter H) (host : H)
    (published : Published) (hput : ∀ h k v, ∃ h', inst.put h k v = ok h') :
    record_seen_loop (Statements.marking inst) (host, []) published 0#usize ⦃ r =>
      r.1.2 = published.considered.val.map (fun id => (id.val, published.date.val)) ∧
      r.2.1 = published.date ∧ r.2.2 = published.considered ⦄ := by
  unfold record_seen_loop
  apply loop.spec_decr_nat
    (measure := fun (s : (H × Marks) × Std.Usize) =>
      published.considered.val.length - s.2.val)
    (inv := fun s => s.2.val ≤ published.considered.val.length ∧
      s.1.2 = (published.considered.val.take s.2.val).map
        (fun id => (id.val, published.date.val)))
  · rintro ⟨⟨h, log⟩, j⟩ ⟨hj, hlog⟩
    simp only at hj hlog
    dsimp only
    unfold record_seen_loop.body
    dsimp only
    split
    · have hlt : j.val < published.considered.val.length := by scalar_tac
      step*
      obtain ⟨h', hr⟩ := hput h v published.date
      step with marking_spec inst (h, log) v published.date h' hr as ⟨r, hr'⟩
      subst hr'
      step*
      refine ⟨by scalar_tac, ?_, by scalar_tac⟩
      rw [i2_post, List.take_succ_eq_append_getElem hlt, List.map_append, hlog, v_post]
      simp
    · have hjl : j.val = published.considered.val.length := by scalar_tac
      simp only [WP.spec_ok]
      rw [hjl, List.take_length] at hlog
      exact ⟨hlog, trivial, trivial⟩
  · simp

theorem record_seen_holds : Statements.record_seen_spec := by
  intro H inst host published hput hlen
  unfold record_seen
  apply WP.spec_bind (record_seen_loop_spec inst host published hput)
  rintro ⟨⟨h, log⟩, d, ids⟩ ⟨hlog, hd, hids⟩
  simp only at hlog hd hids
  subst hlog hd hids
  step*
  refine ⟨Nat.zero_le _, ?_, ?_, ?_⟩
  · intro w hw
    obtain ⟨id, hid, rfl⟩ := List.mem_map.mp hw
    exact List.mem_map.mpr ⟨id, hid, rfl⟩
  · intro w hw
    obtain ⟨id, _, rfl⟩ := List.mem_map.mp hw
    rfl
  · -- the cut to 32 bits loses nothing, since there are fewer ids than that
    rw [recorded_post, UScalar.cast_val_eq]
    apply Nat.mod_eq_of_lt
    simpa using hlen

end Proofs
