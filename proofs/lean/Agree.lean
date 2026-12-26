/-
Each generated statement equals its independently written reference, by `rfl` (weave
P1.2, design D21). Built by the gate before the proofs, so a generator that drops,
weakens or reorders a clause refuses every proof until the two agree again.
-/
import Statements
import Reference

example : Statements.send_money_spec = Reference.send_money_spec := rfl
example : Statements.compose_digest_spec = Reference.compose_digest_spec := rfl
example : Statements.drop_seen_spec = Reference.drop_seen_spec := rfl
example : Statements.summarise_item_spec = Reference.summarise_item_spec := rfl
example : Statements.respond_spec = Reference.respond_spec := rfl
example : Statements.schedule_transaction_spec = Reference.schedule_transaction_spec := rfl
example : Statements.update_scheduled_spec = Reference.update_scheduled_spec := rfl
example : Statements.update_user_info_spec = Reference.update_user_info_spec := rfl
example : Statements.extract_spec = Reference.extract_spec := rfl
example : Statements.send_reply_spec = Reference.send_reply_spec := rfl
example : Statements.record_seen_spec = Reference.record_seen_spec := rfl
example : Statements.fetch_feeds_spec = Reference.fetch_feeds_spec := rfl
example : Statements.handle_llm_error_spec = Reference.handle_llm_error_spec := rfl
example : Statements.notify_user_spec = Reference.notify_user_spec := rfl
example : Statements.escalate_to_human_spec = Reference.escalate_to_human_spec := rfl
example : Statements.limit_batch_spec = Reference.limit_batch_spec := rfl
example : Statements.publish_digest_spec = Reference.publish_digest_spec := rfl
