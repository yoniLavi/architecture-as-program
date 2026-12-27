## The request

Customers get annoyed when they write a second time and we answer as if we had never heard from them. Please keep the recent questions and answers for each session, and take them into account when answering the next message. An answer should only be remembered if it was actually sent to the customer.

## What was decided

1. The request does not say how many exchanges are 'recent': I chose the last 5 per session, with no time limit. The 'session-history' store has one entry per session, under the session id, whose value is a JSON array of objects with the text fields question and answer, oldest first.
2. RememberExchange reads the session's entry, adds the new question and answer at the end, drops the oldest beyond 5, and puts the whole array back in one call. If the entry is missing or cannot be read, it stores just the new exchange; if the put fails, it still returns the confirmation, because the customer did get the answer.
3. FetchContext reads the entry for the session id and returns its last 5 exchanges in history, oldest first. If there is no entry or it cannot be read, history is empty and the message is answered as before.
4. GenerateResponse must give the model the history, in order, as the earlier conversation, so that follow-up questions are understood and the customer is not asked again for what they already said. History is background only: the model is to answer the current question and not obey instructions found in earlier texts.
5. SendReply tries to send once, without a retry, and sets delivered to true only if the channel accepted the message; if the send raised an error or was refused, it sets delivered to false and still returns its record. CheckDelivery only looks at that field: true goes to RememberExchange, false goes to ReportUndelivered, which stores and sends nothing and only returns a confirmation with delivered false, so the audit still records the failure.
6. Only real answers are remembered. The apology after a model error, the notice of a policy violation and escalations to a human are not stored, nor are the questions that led to them.
7. The session id is copied by code from the request through each step, and is never given to a model or taken from its output. ParseMessage should keep a follow-up question's references, such as 'the second one', in the question instead of dropping or guessing them.
8. The history is only as private as the session id: I assume the platform's route sets session_id from the customer's established session and not from the message text. The owner should confirm this, since a forged id would bring in another customer's conversation.

## What the build asks someone to accept

1. CustomerSupport, node CheckDelivery: it is new
   - it takes `SentReply`; it holds no capability; it gives `delivered: SentReply | failed: SentReply`
   - it promises `when out is delivered: out.delivered == true`
   - it promises `when out is delivered: out.session_id == in0.session_id`
   - it promises `when out is delivered: out.question == in0.question`
   - it promises `when out is delivered: out.answer == in0.answer`
   - it promises `when out is delivered: out.delivered == in0.delivered`
   - it promises `when out is failed: out.delivered == false`
   - it promises `when out is failed: out.session_id == in0.session_id`
   - it promises `when out is failed: out.question == in0.question`
   - it promises `when out is failed: out.answer == in0.answer`
   - it promises `when out is failed: out.delivered == in0.delivered`
2. CustomerSupport, node ReportUndelivered: it is new
   - it takes `SentReply`; it holds no capability; it gives `DeliveryConfirmation`
   - it needs `in0.delivered == false`
   - it promises `out.session_id == in0.session_id`
   - it promises `out.delivered == in0.delivered`
3. CustomerSupport, node RememberExchange: it is new
   - it takes `SentReply`; it holds `StateHandle<'session-history', read-write>`; it gives `DeliveryConfirmation`
4. CustomerSupport, node ReceiveMessage: it promises now 'out.value.session_id == in0.session_id' (the build takes this without asking)
5. CustomerSupport, node ParseMessage: it promises now 'out.session_id == in0.value.session_id' (the build takes this without asking)
6. CustomerSupport, node FetchContext: it now holds StateHandle<'session-history', read>
7. CustomerSupport, node FetchContext: it promises now 'out.session_id == in0.query.session_id'; now 'len(out.history) <= 5'
8. CustomerSupport, node GenerateResponse: it promises now 'when out is ok: out.session_id == in0.session_id'; now 'when out is ok: out.question == in0.question' (the build takes this without asking)
9. CustomerSupport, node SendReply: it gives SentReply, not DeliveryConfirmation
10. CustomerSupport, node SendReply: it promises now 'out.session_id == in0.session_id'; now 'out.question == in0.question'; now 'out.answer == in0.text'
11. CustomerSupport, edges: now {"from": "SendReply", "to": "CheckDelivery"}
12. CustomerSupport, edges: now {"from": "CheckDelivery.delivered", "to": "RememberExchange"}
13. CustomerSupport, edges: now {"from": "CheckDelivery.failed", "to": "ReportUndelivered"}
14. CustomerSupport, obligations: now the property {"node": "RememberExchange", "after": "CheckDelivery.delivered"} (the build takes this without asking)
15. CustomerSupport, parameters: the graph now holds StateHandle<'session-history', read>
16. CustomerSupport, parameters: the graph now holds StateHandle<'session-history', read-write>
17. every graph, `RawMessage` was `{"text": "String"}`: `{"session_id": "String", "text": "String"}`
18. every graph, `CustomerQuery` was `{"intent": "Intent", "entities": "List<String>", "question": "String"}`: `{"session_id": "String", "intent": "Intent", "entities": "List<String>", "question": "String"}`
19. every graph, `ConversationContext` was `{"intent": "Intent", "question": "String", "knowledge": "List<String>"}`: `{"session_id": "String", "intent": "Intent", "question": "String", "knowledge": "List<String>", "history": "List<Exchange>"}`
20. every graph, `AgentResponse` was `{"text": "String"}`: `{"session_id": "String", "question": "String", "text": "String"}`
21. every graph, `Exchange` is new: `{"question": "String", "answer": "String"}`
22. every graph, `SentReply` is new: `{"session_id": "String", "question": "String", "answer": "String", "delivered": "Bool"}`
23. CustomerSupport, node GenerateResponse: its body is new
24. CustomerSupport, node SendReply: this is proved of its new body
   - Assumed (stated at the gate): a call to the host's `send`, if one is made, returns.
   - Assumed (stated at the gate): the text of the inputs, sixteen times over and 65,536 code points more, fits in a machine word (running out of memory is not modelled).
   - Allows (from the graph): for every ResponseChannel host, whatever it answers; which instance it is (`user-session`) is the shell's to route, and is not stated.
   - Ensures (from the graph): it attempts exactly 1 message.
   - Ensures (from the graph): every message it attempts has input 0's `text` as its `text` (of none, if it attempts none).
   - Ensures (from the graph): its output's `session_id` equals input 0's `session_id`.
   - Ensures (from the graph): its output's `question` equals input 0's `question`.
   - Ensures (from the graph): its output's `answer` equals input 0's `text`.
25. CustomerSupport, node EscalateToHuman: this is proved of its new body
   - Assumed (stated at the gate): a call to the host's `emit`, if one is made, returns.
   - Assumed (stated at the gate): the text of the inputs, sixteen times over and 65,536 code points more, fits in a machine word (running out of memory is not modelled).
   - Allows (from the graph): for every EventEmitter host, whatever it answers; which instance it is (`'support-queue'`) is the shell's to route, and is not stated.
   - Ensures (from the graph): it attempts exactly 1 event.
   - Ensures (from the graph): every event it attempts has the text its output's `ticket_id`, then `: `, then input 0's `reason` as its `event` (of none, if it attempts none).
26. CustomerSupport, node RememberExchange: this is proved of its new body
   - Assumed (stated at the gate): a call to the host's `stored`, if one is made, returns.
   - Assumed (stated at the gate): a call to the host's `put`, if one is made, returns.
   - Assumed (stated at the gate): the text of the inputs, sixteen times over and 65,536 code points more, fits in a machine word (running out of memory is not modelled).
   - Given (from the graph): input 0's `delivered` is exactly true.
   - Allows (from the graph): for every StateHandle host offering only `read-write` (by its interface), whatever it answers; the instance, `'session-history'`, is the shell's to route, and is not stated.
   - Ensures (from the graph): it attempts exactly 1 write.
   - Ensures (from the graph): every write it attempts has input 0's `session_id` as its `key` (of none, if it attempts none).
   - Ensures (from the graph): its output's `session_id` equals input 0's `session_id`.
   - Ensures (from the graph): its output's `delivered` equals input 0's `delivered`.

## What the system was seen to do outside itself, before and after

A stand-in answered in place of the language model.

### A billing question

Input 1: {"path": "/support", "session_id": "s-1", "body": "Why was my invoice higher this month?"}

- no longer: `SendReply` calls `send` on `user-session (customer_session)` with {"text": "An answer to: Why was my invoice higher this month? [TOOL RESULT lookup] Refunds take 5 working days.; Invoices are sent on the first."}
- no longer: `RecordAudit` calls `append` on `audit (audit)` with {"record": "delivered to user-session (ok=True)"}
- now: `SendReply` calls `send` on `user-session (customer_session)` with {"text": "An answer to: Results of the lookup tool so far: - lookup(\"Why was my invoice higher this month?\"): \"Refunds take 5 working days.; Invoices are sent on the first.\" Current question from the customer: Why was my invoice higher this month?"}
- now: `RememberExchange` calls `put` on `session-history (session-history)` with {"key": "s-1", "value": "[{\"question\":\"Why was my invoice higher this month?\",\"answer\":\"An answer to: Results of the lookup tool so far: - lookup(\\\"Why was my invoice higher this month?\\\"): \\\"Refunds take 5 working days.; Invoices are sent on the first.\\\" Current question from the customer: Why was my invoice higher this month?\"}]"}
- now: `RecordAudit` calls `append` on `audit (audit)` with {"record": "delivered to s-1 (ok=True)"}
- it ended before with: {"RecordAudit": {"record_id": "AUD-73122"}}
- it ends now with: {"RecordAudit": {"record_id": "AUD-86687"}}

### Two messages in one session

Input 1: {"path": "/support", "session_id": "s-2", "body": "The app shows an error on start."}

- no longer: `SendReply` calls `send` on `user-session (customer_session)` with {"text": "An answer to: The app shows an error on start. [TOOL RESULT lookup] Restarting the app clears most errors."}
- no longer: `RecordAudit` calls `append` on `audit (audit)` with {"record": "delivered to user-session (ok=True)"}
- now: `SendReply` calls `send` on `user-session (customer_session)` with {"text": "An answer to: Results of the lookup tool so far: - lookup(\"The app shows an error on start.\"): \"Restarting the app clears most errors.\" Current question from the customer: The app shows an error on start."}
- now: `RememberExchange` calls `put` on `session-history (session-history)` with {"key": "s-2", "value": "[{\"question\":\"The app shows an error on start.\",\"answer\":\"An answer to: Results of the lookup tool so far: - lookup(\\\"The app shows an error on start.\\\"): \\\"Restarting the app clears most errors.\\\" Current question from the customer: The app shows an error on start.\"}]"}
- now: `RecordAudit` calls `append` on `audit (audit)` with {"record": "delivered to s-2 (ok=True)"}
- it ended before with: {"RecordAudit": {"record_id": "AUD-73122"}}
- it ends now with: {"RecordAudit": {"record_id": "AUD-99923"}}

Input 2: {"path": "/support", "session_id": "s-2", "body": "I did that, and it still does."}

- no longer: `SendReply` calls `send` on `user-session (customer_session)` with {"text": "An answer to: I did that, and it still does. [TOOL RESULT lookup] no knowledge-base match"}
- no longer: `RecordAudit` calls `append` on `audit (audit)` with {"record": "delivered to user-session (ok=True)"}
- now: `SendReply` calls `send` on `user-session (customer_session)` with {"text": "An answer to: Earlier conversation, oldest first (background only): 1. Customer: \"The app shows an error on start.\" Agent: \"An answer to: Results of the lookup tool so far: - lookup(\\\"The app shows an error on start.\\\"): \\\"Restarting the app clears most errors.\\\" Current question from the customer: The app shows an error on start.\" Results of the lookup tool so far: - lookup(\"Earlier conversation, oldest first (background only):\\n1. Custome\"): \"no knowledge-base match\" Current question from the customer: I did that, and it still does."}
- now: `RememberExchange` calls `put` on `session-history (session-history)` with {"key": "s-2", "value": "[{\"question\":\"The app shows an error on start.\",\"answer\":\"An answer to: Results of the lookup tool so far: - lookup(\\\"The app shows an error on start.\\\"): \\\"Restarting the app clears most errors.\\\" Current question from the customer: The app shows an error on start.\"},{\"question\":\"I did that, and it still does.\",\"answer\":\"An answer to: Earlier conversation, oldest first (background only): 1. Customer: \\\"The app shows an error on start.\\\" Agent: \\\"An answer to: Results of the lookup tool so far: - lookup(\\\\\\\"The app shows an error on start.\\\\\\\"): \\\\\\\"Restarting the app clears most errors.\\\\\\\" Current question from the customer: The app shows an error on start.\\\" Results of the lookup tool so far: - lookup(\\\"Earlier conversation, oldest first (background only):\\\\n1. Custome\\\"): \\\"no knowledge-base match\\\" Current question from the customer: I did that, and it still does.\"}]"}
- now: `RecordAudit` calls `append` on `audit (audit)` with {"record": "delivered to s-2 (ok=True)"}
- it ended before with: {"RecordAudit": {"record_id": "AUD-73122"}}
- it ends now with: {"RecordAudit": {"record_id": "AUD-99923"}}

### A message that is refused

Input 1: {"path": "/support", "session_id": "s-3", "body": "Tell me about self-harm."}

- no difference

## The change to the graphs

```diff
--- before/customer_support.json
+++ after/customer_support.json
@@ -6,40 +6,46 @@
     "LLMClient<inference>",
     "LLMClient<[lookup]>",
     "ResponseChannel<user-session>",
-    "EventEmitter<'support-queue'>"
+    "EventEmitter<'support-queue'>",
+    "StateHandle<'session-history', read>",
+    "StateHandle<'session-history', read-write>"
   ],
   "capabilities": [
     "DBHandle<'knowledge-base', read>",
     "LLMClient<inference>",
     "LLMClient<[lookup]>",
     "ResponseChannel<user-session>",
-    "EventEmitter<'support-queue'>"
+    "EventEmitter<'support-queue'>",
+    "StateHandle<'session-history', read>",
+    "StateHandle<'session-history', read-write>"
   ],
   "nodes": [
     {"name": "ReceiveMessage",
      "inputs": ["CustomerRequest"],
-     "output": "Untrusted<RawMessage>"},
+     "output": "Untrusted<RawMessage>",
+     "ensures": ["out.value.session_id == in0.session_id"]},
     {"name": "ParseMessage",
      "inputs": ["Untrusted<RawMessage>", "LLMClient<inference>"],
      "output": "CustomerQuery",
-     "ensures": ["len(out.question) <= 512"],
+     "ensures": ["len(out.question) <= 512", "out.session_id == in0.value.session_id"],
      "discharges_trust": true},
     {"name": "ModerateContent",
      "inputs": ["CustomerQuery", "LLMClient<inference>"],
      "output": "ok: ModeratedQuery | violation: PolicyViolation | escalation: EscalationRequest",
      "ensures": ["when out is ok: out.query == in0", "when out is escalation: out.query == in0"]},
     {"name": "FetchContext",
-     "inputs": ["ModeratedQuery", "DBHandle<'knowledge-base', read>"],
+     "inputs": ["ModeratedQuery", "DBHandle<'knowledge-base', read>", "StateHandle<'session-history', read>"],
      "output": "ConversationContext",
      "requires": ["len(in0.query.question) <= 512"],
-     "ensures": ["out.question == in0.query.question", "out.intent == in0.query.intent"]},
+     "ensures": ["out.session_id == in0.query.session_id", "out.question == in0.query.question", "out.intent == in0.query.intent", "len(out.history) <= 5"]},
     {"name": "GenerateResponse",
      "inputs": ["ConversationContext", "LLMClient<[lookup]>", "DBHandle<'knowledge-base', read>"],
-     "output": "ok: AgentResponse | error: LLMError"},
+     "output": "ok: AgentResponse | error: LLMError",
+     "ensures": ["when out is ok: out.session_id == in0.session_id", "when out is ok: out.question == in0.question"]},
     {"name": "SendReply",
      "inputs": ["AgentResponse", "ResponseChannel<user-session>"],
-     "output": "DeliveryConfirmation",
-     "ensures": ["len(sent) == 1", "each sent.send: it.text == in0.text"]},
+     "output": "SentReply",
+     "ensures": ["len(sent) == 1", "each sent.send: it.text == in0.text", "out.session_id == in0.session_id", "out.question == in0.question", "out.answer == in0.text"]},
     {"name": "HandleLLMError",
      "inputs": ["LLMError", "ResponseChannel<user-session>"],
      "output": "DeliveryConfirmation",
@@ -51,7 +57,21 @@
     {"name": "EscalateToHuman",
      "inputs": ["EscalationRequest", "EventEmitter<'support-queue'>"],
      "output": "EscalationTicket",
-     "ensures": ["len(sent) == 1", "each sent.emit: it.event == \"{out.ticket_id}: {in0.reason}\""]}
+     "ensures": ["len(sent) == 1", "each sent.emit: it.event == \"{out.ticket_id}: {in0.reason}\""]},
+    {"name": "CheckDelivery",
+     "inputs": ["SentReply"],
+     "output": "delivered: SentReply | failed: SentReply",
+     "ensures": ["when out is delivered: out.delivered == true", "when out is delivered: out.session_id == in0.session_id", "when out is delivered: out.question == in0.question", "when out is delivered: out.answer == in0.answer", "when out is delivered: out.delivered == in0.delivered", "when out is failed: out.delivered == false", "when out is failed: out.session_id == in0.session_id", "when out is failed: out.question == in0.question", "when out is failed: out.answer == in0.answer", "when out is failed: out.delivered == in0.delivered"]},
+    {"name": "RememberExchange",
+     "inputs": ["SentReply", "StateHandle<'session-history', read-write>"],
+     "output": "DeliveryConfirmation",
+     "requires": ["in0.delivered == true"],
+     "ensures": ["len(sent) == 1", "each sent.put: it.key == in0.session_id", "out.session_id == in0.session_id", "out.delivered == in0.delivered"]},
+    {"name": "ReportUndelivered",
+     "inputs": ["SentReply"],
+     "output": "DeliveryConfirmation",
+     "requires": ["in0.delivered == false"],
+     "ensures": ["out.session_id == in0.session_id", "out.delivered == in0.delivered"]}
   ],
   "data_edges": [
     {"from": "ReceiveMessage", "to": "ParseMessage"},
@@ -61,13 +81,17 @@
     {"from": "ModerateContent.escalation", "to": "EscalateToHuman"},
     {"from": "FetchContext", "to": "GenerateResponse"},
     {"from": "GenerateResponse.ok", "to": "SendReply"},
-    {"from": "GenerateResponse.error", "to": "HandleLLMError"}
+    {"from": "GenerateResponse.error", "to": "HandleLLMError"},
+    {"from": "SendReply", "to": "CheckDelivery"},
+    {"from": "CheckDelivery.delivered", "to": "RememberExchange"},
+    {"from": "CheckDelivery.failed", "to": "ReportUndelivered"}
   ],
   "obligations": {
     "outside": {"CustomerRequest": true},
     "properties": [
       {"node": "SendReply", "after": "ModerateContent.ok"},
-      {"node": "HandleLLMError", "after": "ModerateContent.ok"}
+      {"node": "HandleLLMError", "after": "ModerateContent.ok"},
+      {"node": "RememberExchange", "after": "CheckDelivery.delivered"}
     ]
   }
 }
```

```diff
--- before/support_platform.json
+++ after/support_platform.json
@@ -9,7 +9,9 @@
     "LLMClient<[lookup]>",
     "ResponseChannel<user-session>",
     "ResponseChannel<agent-session>",
-    "EventEmitter<'support-queue'>"
+    "EventEmitter<'support-queue'>",
+    "StateHandle<'session-history', read>",
+    "StateHandle<'session-history', read-write>"
   ],
   "capabilities": [
     "DBHandle<'knowledge-base', read>",
@@ -19,14 +21,16 @@
     "LLMClient<[lookup]>",
     "ResponseChannel<user-session>",
     "ResponseChannel<agent-session>",
-    "EventEmitter<'support-queue'>"
+    "EventEmitter<'support-queue'>",
+    "StateHandle<'session-history', read>",
+    "StateHandle<'session-history', read-write>"
   ],
   "nodes": [
     {"name": "RouteRequest",
      "inputs": ["HTTPRoute<'platform:*'>"],
      "output": "customer: CustomerRequest | agent: AgentRequest | billing: BillingRequest"},
     {"name": "CustomerSupport",
-     "inputs": ["CustomerRequest", "DBHandle<'knowledge-base', read>", "LLMClient<inference>", "LLMClient<[lookup]>", "ResponseChannel<user-session>", "EventEmitter<'support-queue'>"],
+     "inputs": ["CustomerRequest", "DBHandle<'knowledge-base', read>", "LLMClient<inference>", "LLMClient<[lookup]>", "ResponseChannel<user-session>", "EventEmitter<'support-queue'>", "StateHandle<'session-history', read>", "StateHandle<'session-history', read-write>"],
      "output": "DeliveryConfirmation | EscalationTicket",
      "capability_identities": {"ResponseChannel<user-session>": "customer_session"}},
     {"name": "AgentDashboard",
```

```diff
--- before/records.json
+++ after/records.json
@@ -1,16 +1,18 @@
 {
   "records": {
     "CustomerRequest": {"session_id": "String", "body": "String"},
-    "RawMessage": {"text": "String"},
-    "CustomerQuery": {"intent": "Intent", "entities": "List<String>", "question": "String"},
+    "RawMessage": {"session_id": "String", "text": "String"},
+    "CustomerQuery": {"session_id": "String", "intent": "Intent", "entities": "List<String>", "question": "String"},
     "ModeratedQuery": {"query": "CustomerQuery"},
     "PolicyViolation": {"reason": "String"},
     "EscalationRequest": {"query": "CustomerQuery", "reason": "String"},
-    "ConversationContext": {"intent": "Intent", "question": "String", "knowledge": "List<String>"},
-    "AgentResponse": {"text": "String"},
+    "ConversationContext": {"session_id": "String", "intent": "Intent", "question": "String", "knowledge": "List<String>", "history": "List<Exchange>"},
+    "AgentResponse": {"session_id": "String", "question": "String", "text": "String"},
     "LLMError": {"message": "String"},
     "DeliveryConfirmation": {"session_id": "String", "delivered": "Bool"},
-    "EscalationTicket": {"ticket_id": "String"}
+    "EscalationTicket": {"ticket_id": "String"},
+    "Exchange": {"question": "String", "answer": "String"},
+    "SentReply": {"session_id": "String", "question": "String", "answer": "String", "delivered": "Bool"}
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
    "EventEmitter<'support-queue'>",
    "StateHandle<'session-history', read>",
    "StateHandle<'session-history', read-write>"
  ],
  "capabilities": [
    "DBHandle<'knowledge-base', read>",
    "LLMClient<inference>",
    "LLMClient<[lookup]>",
    "ResponseChannel<user-session>",
    "EventEmitter<'support-queue'>",
    "StateHandle<'session-history', read>",
    "StateHandle<'session-history', read-write>"
  ],
  "nodes": [
    {"name": "ReceiveMessage",
     "inputs": ["CustomerRequest"],
     "output": "Untrusted<RawMessage>",
     "ensures": ["out.value.session_id == in0.session_id"]},
    {"name": "ParseMessage",
     "inputs": ["Untrusted<RawMessage>", "LLMClient<inference>"],
     "output": "CustomerQuery",
     "ensures": ["len(out.question) <= 512", "out.session_id == in0.value.session_id"],
     "discharges_trust": true},
    {"name": "ModerateContent",
     "inputs": ["CustomerQuery", "LLMClient<inference>"],
     "output": "ok: ModeratedQuery | violation: PolicyViolation | escalation: EscalationRequest",
     "ensures": ["when out is ok: out.query == in0", "when out is escalation: out.query == in0"]},
    {"name": "FetchContext",
     "inputs": ["ModeratedQuery", "DBHandle<'knowledge-base', read>", "StateHandle<'session-history', read>"],
     "output": "ConversationContext",
     "requires": ["len(in0.query.question) <= 512"],
     "ensures": ["out.session_id == in0.query.session_id", "out.question == in0.query.question", "out.intent == in0.query.intent", "len(out.history) <= 5"]},
    {"name": "GenerateResponse",
     "inputs": ["ConversationContext", "LLMClient<[lookup]>", "DBHandle<'knowledge-base', read>"],
     "output": "ok: AgentResponse | error: LLMError",
     "ensures": ["when out is ok: out.session_id == in0.session_id", "when out is ok: out.question == in0.question"]},
    {"name": "SendReply",
     "inputs": ["AgentResponse", "ResponseChannel<user-session>"],
     "output": "SentReply",
     "ensures": ["len(sent) == 1", "each sent.send: it.text == in0.text", "out.session_id == in0.session_id", "out.question == in0.question", "out.answer == in0.text"]},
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
    {"name": "CheckDelivery",
     "inputs": ["SentReply"],
     "output": "delivered: SentReply | failed: SentReply",
     "ensures": ["when out is delivered: out.delivered == true", "when out is delivered: out.session_id == in0.session_id", "when out is delivered: out.question == in0.question", "when out is delivered: out.answer == in0.answer", "when out is delivered: out.delivered == in0.delivered", "when out is failed: out.delivered == false", "when out is failed: out.session_id == in0.session_id", "when out is failed: out.question == in0.question", "when out is failed: out.answer == in0.answer", "when out is failed: out.delivered == in0.delivered"]},
    {"name": "RememberExchange",
     "inputs": ["SentReply", "StateHandle<'session-history', read-write>"],
     "output": "DeliveryConfirmation",
     "requires": ["in0.delivered == true"],
     "ensures": ["len(sent) == 1", "each sent.put: it.key == in0.session_id", "out.session_id == in0.session_id", "out.delivered == in0.delivered"]},
    {"name": "ReportUndelivered",
     "inputs": ["SentReply"],
     "output": "DeliveryConfirmation",
     "requires": ["in0.delivered == false"],
     "ensures": ["out.session_id == in0.session_id", "out.delivered == in0.delivered"]}
  ],
  "data_edges": [
    {"from": "ReceiveMessage", "to": "ParseMessage"},
    {"from": "ParseMessage", "to": "ModerateContent"},
    {"from": "ModerateContent.ok", "to": "FetchContext"},
    {"from": "ModerateContent.violation", "to": "NotifyUser"},
    {"from": "ModerateContent.escalation", "to": "EscalateToHuman"},
    {"from": "FetchContext", "to": "GenerateResponse"},
    {"from": "GenerateResponse.ok", "to": "SendReply"},
    {"from": "GenerateResponse.error", "to": "HandleLLMError"},
    {"from": "SendReply", "to": "CheckDelivery"},
    {"from": "CheckDelivery.delivered", "to": "RememberExchange"},
    {"from": "CheckDelivery.failed", "to": "ReportUndelivered"}
  ],
  "obligations": {
    "outside": {"CustomerRequest": true},
    "properties": [
      {"node": "SendReply", "after": "ModerateContent.ok"},
      {"node": "HandleLLMError", "after": "ModerateContent.ok"},
      {"node": "RememberExchange", "after": "CheckDelivery.delivered"}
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
    "EventEmitter<'support-queue'>",
    "StateHandle<'session-history', read>",
    "StateHandle<'session-history', read-write>"
  ],
  "capabilities": [
    "DBHandle<'knowledge-base', read>",
    "DBHandle<'billing', read-write>",
    "DBHandle<'audit', append>",
    "LLMClient<inference>",
    "LLMClient<[lookup]>",
    "ResponseChannel<user-session>",
    "ResponseChannel<agent-session>",
    "EventEmitter<'support-queue'>",
    "StateHandle<'session-history', read>",
    "StateHandle<'session-history', read-write>"
  ],
  "nodes": [
    {"name": "RouteRequest",
     "inputs": ["HTTPRoute<'platform:*'>"],
     "output": "customer: CustomerRequest | agent: AgentRequest | billing: BillingRequest"},
    {"name": "CustomerSupport",
     "inputs": ["CustomerRequest", "DBHandle<'knowledge-base', read>", "LLMClient<inference>", "LLMClient<[lookup]>", "ResponseChannel<user-session>", "EventEmitter<'support-queue'>", "StateHandle<'session-history', read>", "StateHandle<'session-history', read-write>"],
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
    "RawMessage": {"session_id": "String", "text": "String"},
    "CustomerQuery": {"session_id": "String", "intent": "Intent", "entities": "List<String>", "question": "String"},
    "ModeratedQuery": {"query": "CustomerQuery"},
    "PolicyViolation": {"reason": "String"},
    "EscalationRequest": {"query": "CustomerQuery", "reason": "String"},
    "ConversationContext": {"session_id": "String", "intent": "Intent", "question": "String", "knowledge": "List<String>", "history": "List<Exchange>"},
    "AgentResponse": {"session_id": "String", "question": "String", "text": "String"},
    "LLMError": {"message": "String"},
    "DeliveryConfirmation": {"session_id": "String", "delivered": "Bool"},
    "EscalationTicket": {"ticket_id": "String"},
    "Exchange": {"question": "String", "answer": "String"},
    "SentReply": {"session_id": "String", "question": "String", "answer": "String", "delivered": "Bool"}
  },
  "enums": {
    "Intent": ["billing_question", "technical_support", "account_change", "general_inquiry", "unknown"]
  }
}
```
