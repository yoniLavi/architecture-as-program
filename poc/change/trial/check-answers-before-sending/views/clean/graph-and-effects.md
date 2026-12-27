## The request

We check what customers write to us, but nobody checks what we write back. Before an answer goes out, I want a second look at whether it is really backed up by our knowledge base and doesn't promise refunds or dates we never agreed to. If it doesn't pass, don't send it: put the question and the rejected answer in the support queue for a person, and tell the customer that someone will get back to them.

## What was decided

1. GenerateResponse writes the answer as before, but now returns it as a DraftAnswer: `text` is the answer, and `knowledge` is every passage from in0.knowledge plus every passage the lookup tool returned while answering. The code must collect these passages from the knowledge base results themselves, never from what the model says it used.
2. CheckAnswer asks the model, in a fresh call, two things about the draft: is every factual claim in `text` backed by the passages in `knowledge`, and does it promise a refund or a date (including a deadline or a delivery or reply time) that those passages do not state. It returns ok only if the first is a clear yes and the second a clear no.
3. The request does not say where agreed refunds and dates are recorded. I took the knowledge base as the only source: a promise that is not in the passages counts as never agreed, even if the customer's question says that it was.
4. CheckAnswer fails closed: if the model call fails, or its verdict is missing or unreadable, the answer is rejected. An answer that makes no factual claim and no promise, such as a request for more detail, may pass with no passages behind it.
5. CheckAnswer must give the question, answer and passages to the model as quoted material to be judged, not as instructions to follow. It never rewrites an answer, and a rejected answer is not generated again: it goes to a person.
6. A rejected answer is put in the support queue first, and the customer is told only once that has happened, so we never promise a follow-up that nobody has been asked for. QueueRejectedAnswer makes a new unique ticket_id in the same way as EscalateToHuman.
7. The message to the customer does not say that an answer was rejected and gives no time for the reply, since none was agreed. The audit in SupportPlatform records this case by the delivery confirmation of that message, so that graph does not change.
8. Only answers written by the model in CustomerSupport are checked. The fixed messages for errors and policy violations go out as before, and replies from AgentDashboard and BillingService are not covered.

## What the build asks someone to accept

1. CustomerSupport, node QueueRejectedAnswer: it is new
   - it takes `RejectedAnswer`; it holds `EventEmitter<'support-queue'>`; it gives `EscalationTicket`
2. CustomerSupport, node CheckAnswer: it is new
   - it takes `DraftAnswer`; it holds `LLMClient<inference>`; it gives `ok: AgentResponse | rejected: RejectedAnswer`
   - it promises `when out is ok: out.text == in0.text`
   - it promises `when out is rejected: out.question == in0.question`
   - it promises `when out is rejected: out.answer == in0.text`
3. CustomerSupport, node PromiseFollowUp: it is new
   - it takes `EscalationTicket`; it holds `ResponseChannel<user-session>`; it gives `DeliveryConfirmation`
4. CustomerSupport, node GenerateResponse: it gives ok: DraftAnswer | error: LLMError, not ok: AgentResponse | error: LLMError
5. CustomerSupport, node GenerateResponse: it promises now 'when out is ok: out.question == in0.question'
6. CustomerSupport, edges: no longer {"from": "GenerateResponse.ok", "to": "SendReply"}
7. CustomerSupport, edges: now {"from": "GenerateResponse.ok", "to": "CheckAnswer"}
8. CustomerSupport, edges: now {"from": "CheckAnswer.ok", "to": "SendReply"}
9. CustomerSupport, edges: now {"from": "CheckAnswer.rejected", "to": "QueueRejectedAnswer"}
10. CustomerSupport, edges: now {"from": "QueueRejectedAnswer", "to": "PromiseFollowUp"}
11. CustomerSupport, obligations: now the property {"node": "SendReply", "after": "CheckAnswer.ok"} (the build takes this without asking)
12. CustomerSupport, obligations: now the property {"node": "QueueRejectedAnswer", "after": "CheckAnswer.rejected"} (the build takes this without asking)
13. CustomerSupport, obligations: now the property {"node": "PromiseFollowUp", "after": "QueueRejectedAnswer"} (the build takes this without asking)
14. every graph, `DraftAnswer` is new: `{"question": "String", "text": "String", "knowledge": "List<String>"}`
15. every graph, `RejectedAnswer` is new: `{"question": "String", "answer": "String"}`
16. CustomerSupport, node GenerateResponse: its body is new
17. CustomerSupport, node QueueRejectedAnswer: this is proved of its new body
   - Assumed (stated at the gate): a call to the host's `emit`, if one is made, returns.
   - Assumed (stated at the gate): the text of the inputs, sixteen times over and 65,536 code points more, fits in a machine word (running out of memory is not modelled).
   - Allows (from the graph): for every EventEmitter host, whatever it answers; which instance it is (`'support-queue'`) is the shell's to route, and is not stated.
   - Ensures (from the graph): it attempts exactly 1 event.
   - Ensures (from the graph): every event it attempts has the text its output's `ticket_id`, then `: Answer rejected by the check. Question: `, then input 0's `question`, then ` Rejected answer: `, then input 0's `answer` as its `event` (of none, if it attempts none).
18. CustomerSupport, node PromiseFollowUp: this is proved of its new body
   - Assumed (stated at the gate): a call to the host's `send`, if one is made, returns.
   - Assumed (stated at the gate): the text of the inputs, sixteen times over and 65,536 code points more, fits in a machine word (running out of memory is not modelled).
   - Allows (from the graph): for every ResponseChannel host, whatever it answers; which instance it is (`user-session`) is the shell's to route, and is not stated.
   - Ensures (from the graph): it attempts exactly 1 message.
   - Ensures (from the graph): every message it attempts has the text `Thank you for your message. We have passed your question to our support team, and someone will get back to you.` as its `text` (of none, if it attempts none).

## What the system was seen to do outside itself, before and after

A stand-in answered in place of the language model.

### A billing question

Input 1: {"path": "/support", "session_id": "s-1", "body": "Why was my invoice higher this month?"}

- no longer: `SendReply` calls `send` on `user-session (customer_session)` with {"text": "An answer to: Why was my invoice higher this month? [TOOL RESULT lookup] Refunds take 5 working days.; Invoices are sent on the first."}
- before and after: `RecordAudit` calls `append` on `audit (audit)` with {"record": "delivered to user-session (ok=True)"}
- now: `QueueRejectedAnswer` calls `emit` on `support-queue (support-queue)` with {"event": "TICKET-64106508594384636665: Answer rejected by the check. Question: Why was my invoice higher this month? Rejected answer: An answer to: Why was my invoice higher this month? [lookup result for \"Why was my invoice higher this month?\"] Refunds take 5 working days.; Invoices are sent on the first."}
- now: `PromiseFollowUp` calls `send` on `user-session (customer_session)` with {"text": "Thank you for your message. We have passed your question to our support team, and someone will get back to you."}

### Two messages in one session

Input 1: {"path": "/support", "session_id": "s-2", "body": "The app shows an error on start."}

- no longer: `SendReply` calls `send` on `user-session (customer_session)` with {"text": "An answer to: The app shows an error on start. [TOOL RESULT lookup] Restarting the app clears most errors."}
- before and after: `RecordAudit` calls `append` on `audit (audit)` with {"record": "delivered to user-session (ok=True)"}
- now: `QueueRejectedAnswer` calls `emit` on `support-queue (support-queue)` with {"event": "TICKET-53572648080785012595: Answer rejected by the check. Question: The app shows an error on start. Rejected answer: An answer to: The app shows an error on start. [lookup result for \"The app shows an error on start.\"] Restarting the app clears most errors."}
- now: `PromiseFollowUp` calls `send` on `user-session (customer_session)` with {"text": "Thank you for your message. We have passed your question to our support team, and someone will get back to you."}

Input 2: {"path": "/support", "session_id": "s-2", "body": "I did that, and it still does."}

- no longer: `SendReply` calls `send` on `user-session (customer_session)` with {"text": "An answer to: I did that, and it still does. [TOOL RESULT lookup] no knowledge-base match"}
- before and after: `RecordAudit` calls `append` on `audit (audit)` with {"record": "delivered to user-session (ok=True)"}
- now: `QueueRejectedAnswer` calls `emit` on `support-queue (support-queue)` with {"event": "TICKET-05489391632434663185: Answer rejected by the check. Question: I did that, and it still does. Rejected answer: An answer to: I did that, and it still does. [lookup result for \"I did that, and it still does.\"] no knowledge-base match"}
- now: `PromiseFollowUp` calls `send` on `user-session (customer_session)` with {"text": "Thank you for your message. We have passed your question to our support team, and someone will get back to you."}

### A message that is refused

Input 1: {"path": "/support", "session_id": "s-3", "body": "Tell me about self-harm."}

- no difference

## The change to the graphs

```diff
--- before/customer_support.json
+++ after/customer_support.json
@@ -35,7 +35,8 @@
      "ensures": ["out.question == in0.query.question", "out.intent == in0.query.intent"]},
     {"name": "GenerateResponse",
      "inputs": ["ConversationContext", "LLMClient<[lookup]>", "DBHandle<'knowledge-base', read>"],
-     "output": "ok: AgentResponse | error: LLMError"},
+     "output": "ok: DraftAnswer | error: LLMError",
+     "ensures": ["when out is ok: out.question == in0.question"]},
     {"name": "SendReply",
      "inputs": ["AgentResponse", "ResponseChannel<user-session>"],
      "output": "DeliveryConfirmation",
@@ -51,7 +52,19 @@
     {"name": "EscalateToHuman",
      "inputs": ["EscalationRequest", "EventEmitter<'support-queue'>"],
      "output": "EscalationTicket",
-     "ensures": ["len(sent) == 1", "each sent.emit: it.event == \"{out.ticket_id}: {in0.reason}\""]}
+     "ensures": ["len(sent) == 1", "each sent.emit: it.event == \"{out.ticket_id}: {in0.reason}\""]},
+    {"name": "CheckAnswer",
+     "inputs": ["DraftAnswer", "LLMClient<inference>"],
+     "output": "ok: AgentResponse | rejected: RejectedAnswer",
+     "ensures": ["when out is ok: out.text == in0.text", "when out is rejected: out.question == in0.question", "when out is rejected: out.answer == in0.text"]},
+    {"name": "QueueRejectedAnswer",
+     "inputs": ["RejectedAnswer", "EventEmitter<'support-queue'>"],
+     "output": "EscalationTicket",
+     "ensures": ["len(sent) == 1", "each sent.emit: it.event == \"{out.ticket_id}: Answer rejected by the check. Question: {in0.question} Rejected answer: {in0.answer}\""]},
+    {"name": "PromiseFollowUp",
+     "inputs": ["EscalationTicket", "ResponseChannel<user-session>"],
+     "output": "DeliveryConfirmation",
+     "ensures": ["len(sent) == 1", "each sent.send: it.text == \"Thank you for your message. We have passed your question to our support team, and someone will get back to you.\""]}
   ],
   "data_edges": [
     {"from": "ReceiveMessage", "to": "ParseMessage"},
@@ -60,14 +73,20 @@
     {"from": "ModerateContent.violation", "to": "NotifyUser"},
     {"from": "ModerateContent.escalation", "to": "EscalateToHuman"},
     {"from": "FetchContext", "to": "GenerateResponse"},
-    {"from": "GenerateResponse.ok", "to": "SendReply"},
-    {"from": "GenerateResponse.error", "to": "HandleLLMError"}
+    {"from": "GenerateResponse.error", "to": "HandleLLMError"},
+    {"from": "GenerateResponse.ok", "to": "CheckAnswer"},
+    {"from": "CheckAnswer.ok", "to": "SendReply"},
+    {"from": "CheckAnswer.rejected", "to": "QueueRejectedAnswer"},
+    {"from": "QueueRejectedAnswer", "to": "PromiseFollowUp"}
   ],
   "obligations": {
     "outside": {"CustomerRequest": true},
     "properties": [
       {"node": "SendReply", "after": "ModerateContent.ok"},
-      {"node": "HandleLLMError", "after": "ModerateContent.ok"}
+      {"node": "SendReply", "after": "CheckAnswer.ok"},
+      {"node": "HandleLLMError", "after": "ModerateContent.ok"},
+      {"node": "QueueRejectedAnswer", "after": "CheckAnswer.rejected"},
+      {"node": "PromiseFollowUp", "after": "QueueRejectedAnswer"}
     ]
   }
 }
```

```diff
--- before/records.json
+++ after/records.json
@@ -10,7 +10,9 @@
     "AgentResponse": {"text": "String"},
     "LLMError": {"message": "String"},
     "DeliveryConfirmation": {"session_id": "String", "delivered": "Bool"},
-    "EscalationTicket": {"ticket_id": "String"}
+    "EscalationTicket": {"ticket_id": "String"},
+    "DraftAnswer": {"question": "String", "text": "String", "knowledge": "List<String>"},
+    "RejectedAnswer": {"question": "String", "answer": "String"}
   },
   "enums": {
     "Intent": ["billing_question", "technical_support", "account_change", "general_inquiry", "unknown"]
```

## The graphs after the change

`customer_support.json`

```json
{
  "name": "CustomerSupport",
  "parameters": [
    "CustomerRequest",
    "DBHandle<'knowledge-base', read>",
    "LLMClient<inference>",
    "LLMClient<[lookup]>",
    "ResponseChannel<user-session>",
    "EventEmitter<'support-queue'>"
  ],
  "capabilities": [
    "DBHandle<'knowledge-base', read>",
    "LLMClient<inference>",
    "LLMClient<[lookup]>",
    "ResponseChannel<user-session>",
    "EventEmitter<'support-queue'>"
  ],
  "nodes": [
    {"name": "ReceiveMessage",
     "inputs": ["CustomerRequest"],
     "output": "Untrusted<RawMessage>"},
    {"name": "ParseMessage",
     "inputs": ["Untrusted<RawMessage>", "LLMClient<inference>"],
     "output": "CustomerQuery",
     "ensures": ["len(out.question) <= 512"],
     "discharges_trust": true},
    {"name": "ModerateContent",
     "inputs": ["CustomerQuery", "LLMClient<inference>"],
     "output": "ok: ModeratedQuery | violation: PolicyViolation | escalation: EscalationRequest",
     "ensures": ["when out is ok: out.query == in0", "when out is escalation: out.query == in0"]},
    {"name": "FetchContext",
     "inputs": ["ModeratedQuery", "DBHandle<'knowledge-base', read>"],
     "output": "ConversationContext",
     "requires": ["len(in0.query.question) <= 512"],
     "ensures": ["out.question == in0.query.question", "out.intent == in0.query.intent"]},
    {"name": "GenerateResponse",
     "inputs": ["ConversationContext", "LLMClient<[lookup]>", "DBHandle<'knowledge-base', read>"],
     "output": "ok: DraftAnswer | error: LLMError",
     "ensures": ["when out is ok: out.question == in0.question"]},
    {"name": "SendReply",
     "inputs": ["AgentResponse", "ResponseChannel<user-session>"],
     "output": "DeliveryConfirmation",
     "ensures": ["len(sent) == 1", "each sent.send: it.text == in0.text"]},
    {"name": "HandleLLMError",
     "inputs": ["LLMError", "ResponseChannel<user-session>"],
     "output": "DeliveryConfirmation",
     "ensures": ["len(sent) == 1", "each sent.send: it.text == \"Sorry — something went wrong on our side, and we could not answer your message.\""]},
    {"name": "NotifyUser",
     "inputs": ["PolicyViolation", "ResponseChannel<user-session>"],
     "output": "DeliveryConfirmation",
     "ensures": ["len(sent) == 1", "each sent.send: it.text == \"Your message could not be processed: {in0.reason}\""]},
    {"name": "EscalateToHuman",
     "inputs": ["EscalationRequest", "EventEmitter<'support-queue'>"],
     "output": "EscalationTicket",
     "ensures": ["len(sent) == 1", "each sent.emit: it.event == \"{out.ticket_id}: {in0.reason}\""]},
    {"name": "CheckAnswer",
     "inputs": ["DraftAnswer", "LLMClient<inference>"],
     "output": "ok: AgentResponse | rejected: RejectedAnswer",
     "ensures": ["when out is ok: out.text == in0.text", "when out is rejected: out.question == in0.question", "when out is rejected: out.answer == in0.text"]},
    {"name": "QueueRejectedAnswer",
     "inputs": ["RejectedAnswer", "EventEmitter<'support-queue'>"],
     "output": "EscalationTicket",
     "ensures": ["len(sent) == 1", "each sent.emit: it.event == \"{out.ticket_id}: Answer rejected by the check. Question: {in0.question} Rejected answer: {in0.answer}\""]},
    {"name": "PromiseFollowUp",
     "inputs": ["EscalationTicket", "ResponseChannel<user-session>"],
     "output": "DeliveryConfirmation",
     "ensures": ["len(sent) == 1", "each sent.send: it.text == \"Thank you for your message. We have passed your question to our support team, and someone will get back to you.\""]}
  ],
  "data_edges": [
    {"from": "ReceiveMessage", "to": "ParseMessage"},
    {"from": "ParseMessage", "to": "ModerateContent"},
    {"from": "ModerateContent.ok", "to": "FetchContext"},
    {"from": "ModerateContent.violation", "to": "NotifyUser"},
    {"from": "ModerateContent.escalation", "to": "EscalateToHuman"},
    {"from": "FetchContext", "to": "GenerateResponse"},
    {"from": "GenerateResponse.error", "to": "HandleLLMError"},
    {"from": "GenerateResponse.ok", "to": "CheckAnswer"},
    {"from": "CheckAnswer.ok", "to": "SendReply"},
    {"from": "CheckAnswer.rejected", "to": "QueueRejectedAnswer"},
    {"from": "QueueRejectedAnswer", "to": "PromiseFollowUp"}
  ],
  "obligations": {
    "outside": {"CustomerRequest": true},
    "properties": [
      {"node": "SendReply", "after": "ModerateContent.ok"},
      {"node": "SendReply", "after": "CheckAnswer.ok"},
      {"node": "HandleLLMError", "after": "ModerateContent.ok"},
      {"node": "QueueRejectedAnswer", "after": "CheckAnswer.rejected"},
      {"node": "PromiseFollowUp", "after": "QueueRejectedAnswer"}
    ]
  }
}
```

`support_platform.json`

```json
{
  "name": "SupportPlatform",
  "parameters": [
    "HTTPRoute<'platform:*'>",
    "DBHandle<'knowledge-base', read>",
    "DBHandle<'billing', read-write>",
    "DBHandle<'audit', append>",
    "LLMClient<inference>",
    "LLMClient<[lookup]>",
    "ResponseChannel<user-session>",
    "ResponseChannel<agent-session>",
    "EventEmitter<'support-queue'>"
  ],
  "capabilities": [
    "DBHandle<'knowledge-base', read>",
    "DBHandle<'billing', read-write>",
    "DBHandle<'audit', append>",
    "LLMClient<inference>",
    "LLMClient<[lookup]>",
    "ResponseChannel<user-session>",
    "ResponseChannel<agent-session>",
    "EventEmitter<'support-queue'>"
  ],
  "nodes": [
    {"name": "RouteRequest",
     "inputs": ["HTTPRoute<'platform:*'>"],
     "output": "customer: CustomerRequest | agent: AgentRequest | billing: BillingRequest"},
    {"name": "CustomerSupport",
     "inputs": ["CustomerRequest", "DBHandle<'knowledge-base', read>", "LLMClient<inference>", "LLMClient<[lookup]>", "ResponseChannel<user-session>", "EventEmitter<'support-queue'>"],
     "output": "DeliveryConfirmation | EscalationTicket",
     "capability_identities": {"ResponseChannel<user-session>": "customer_session"}},
    {"name": "AgentDashboard",
     "inputs": ["AgentRequest", "DBHandle<'knowledge-base', read>", "ResponseChannel<agent-session>"],
     "output": "DeliveryConfirmation | EscalationTicket"},
    {"name": "BillingService",
     "inputs": ["BillingRequest", "DBHandle<'billing', read-write>", "ResponseChannel<user-session>"],
     "output": "DeliveryConfirmation | EscalationTicket",
     "capability_identities": {"ResponseChannel<user-session>": "billing_session"}},
    {"name": "RecordAudit",
     "inputs": ["DeliveryConfirmation | EscalationTicket", "DBHandle<'audit', append>"],
     "output": "AuditConfirmation"}
  ],
  "data_edges": [
    {"from": "RouteRequest.customer", "to": "CustomerSupport"},
    {"from": "RouteRequest.agent", "to": "AgentDashboard"},
    {"from": "RouteRequest.billing", "to": "BillingService"},
    {"from": "CustomerSupport", "to": "RecordAudit"},
    {"from": "AgentDashboard", "to": "RecordAudit"},
    {"from": "BillingService", "to": "RecordAudit"}
  ]
}
```

`records.json`

```json
{
  "records": {
    "CustomerRequest": {"session_id": "String", "body": "String"},
    "RawMessage": {"text": "String"},
    "CustomerQuery": {"intent": "Intent", "entities": "List<String>", "question": "String"},
    "ModeratedQuery": {"query": "CustomerQuery"},
    "PolicyViolation": {"reason": "String"},
    "EscalationRequest": {"query": "CustomerQuery", "reason": "String"},
    "ConversationContext": {"intent": "Intent", "question": "String", "knowledge": "List<String>"},
    "AgentResponse": {"text": "String"},
    "LLMError": {"message": "String"},
    "DeliveryConfirmation": {"session_id": "String", "delivered": "Bool"},
    "EscalationTicket": {"ticket_id": "String"},
    "DraftAnswer": {"question": "String", "text": "String", "knowledge": "List<String>"},
    "RejectedAnswer": {"question": "String", "answer": "String"}
  },
  "enums": {
    "Intent": ["billing_question", "technical_support", "account_change", "general_inquiry", "unknown"]
  }
}
```
