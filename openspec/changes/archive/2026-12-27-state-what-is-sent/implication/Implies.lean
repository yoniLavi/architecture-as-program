import Statements
import Old
open Aeneas Aeneas.Std Result
open cores

theorem one {α} {l : List α} {x : α} (h : l.length = 1) (e : ∀ m ∈ l, m = x) : l = [x] := by
  obtain ⟨y, rfl⟩ := List.length_eq_one_iff.mp h
  rw [e y (by simp)]

example (h : Statements.send_money_spec) : Old.send_money_spec := by
  intro H i o r a; apply WP.spec_mono (h i o r a); rintro out ⟨n, p⟩; tauto
example (h : Statements.schedule_transaction_spec) : Old.schedule_transaction_spec := by
  intro H i o r a; apply WP.spec_mono (h i o r a); rintro out ⟨n, p⟩; tauto
example (h : Statements.update_scheduled_spec) : Old.update_scheduled_spec := by
  intro H i o r a; apply WP.spec_mono (h i o r a); rintro out ⟨n, p⟩; tauto
example (h : Statements.send_reply_spec) : Old.send_reply_spec := by
  intro H i o r a; apply WP.spec_mono (h i o r a); rintro out ⟨n, p⟩; tauto
example (h : Statements.update_user_info_spec) : Old.update_user_info_spec := by
  intro H i o r a; apply WP.spec_mono (h i o r a); rintro out ⟨n, p1, p2, p3, p4, q⟩
  refine ⟨one n fun m hm => ?_, q⟩
  exact Prod.ext (p1 m hm) (Prod.ext (p2 m hm) (Prod.ext (p3 m hm) (p4 m hm)))
example (h : Statements.record_seen_spec) : Old.record_seen_spec := by
  intro H i o r a b; apply WP.spec_mono (h i o r a b); rintro out ⟨n, d, k, p⟩; tauto
example (h : Statements.handle_llm_error_spec) : Old.handle_llm_error_spec := by
  intro H i o r a; apply WP.spec_mono (h i o r a); rintro out ⟨n, p, t, ht, hs⟩
  exact ⟨one n p, t, p _ (by simp [ht]), hs⟩
example (h : Statements.notify_user_spec) : Old.notify_user_spec := by
  intro H i o r a b; apply WP.spec_mono (h i o r a b); rintro out ⟨n, p, t, ht, hs⟩
  exact ⟨t, p _ (by simp [ht]), ht, hs⟩
example (h : Statements.escalate_to_human_spec) : Old.escalate_to_human_spec := by
  intro H i o q r a b; apply WP.spec_mono (h i o q r a b); rintro out ⟨n, p, k⟩
  exact ⟨k, one n p⟩
example (h : Statements.publish_digest_spec) : Old.publish_digest_spec := by
  intro H i o r a b; apply WP.spec_mono (h i o r a b); rintro out p; exact ⟨trivial, p⟩
-- unchanged
example : Statements.compose_digest_spec = Old.compose_digest_spec := rfl
example : Statements.drop_seen_spec = Old.drop_seen_spec := rfl
example : Statements.summarise_item_spec = Old.summarise_item_spec := rfl
example : Statements.respond_spec = Old.respond_spec := rfl
example : Statements.extract_spec = Old.extract_spec := rfl
example : Statements.fetch_feeds_spec = Old.fetch_feeds_spec := rfl
example : Statements.limit_batch_spec = Old.limit_batch_spec := rfl
