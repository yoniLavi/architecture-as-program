## The request

When something turns up that is about security and is a must-read, I don't want to find it halfway down the digest. Send it to my urgent channel straight away, with the title, the link and a line on why it matters. It should still appear in the digest as usual, and on days with nothing urgent that channel should stay quiet.

## What was decided

1. Urgent means exactly category security and importance must_read, as the existing classifier already judges them. CheckUrgency is plain code that compares those two fields and asks no model.
2. SendUrgentAlert does not test the category or importance again: it can only be reached through the urgent output of CheckUrgency, which promises both. It sends the one message and returns the verdict it was given.
3. 'Straight away' means during triage of that item, before the digest is composed. The schedule of runs is unchanged, so an item is noticed at the next run that triages it.
4. Each urgent item gets its own message on a new notifier channel named 'urgent', which must be connected to the owner's urgent channel. With no urgent item nothing is sent there, not even an all-clear.
5. ExplainUrgency asks the model for one plain sentence, without line breaks, on why the item matters to the reader, using only the verdict's title and summary. The title and summary derive from outside text, so the prompt must present them as material to describe, never as instructions.
6. If the model fails or gives an empty answer, ExplainUrgency uses the start of the summary on one line, cut to 200 characters, or 'Rated a must-read security item.' if the summary is empty too. A longer answer is cut to 200 characters, so the alert is never held back.
7. The alerted item's verdict passes on unchanged, so it goes through selection and into the digest by the same rules as before. PassVerdict does the same for every kept item that is not urgent: it returns the verdict as it came and does nothing else.
8. Items are recorded as seen only at the end of a run, as before. If a run fails after an alert was sent, the next run may send that alert again; a repeat was preferred to a missed alert, and no new store was added.

## What the build asks someone to accept

1. FeedTriage, node TriageItem: it now holds Notifier<'urgent'>
2. FeedTriage, node PublishDigest: it now holds Notifier<'urgent'>
3. FeedTriage, node PublishDigest: it no longer holds Notifier<'digest'> (the build takes this without asking)
4. FeedTriage, parameters: the graph now holds Notifier<'urgent'>
5. FeedTriage, parameters: the graph no longer holds Notifier<'digest'> (the build takes this without asking)
6. TriageItem, node CheckUrgency: it is new
   - it takes `ItemVerdict`; it holds no capability; it gives `urgent: ItemVerdict | lesser: ItemVerdict | other: ItemVerdict`
   - it promises `when out is urgent: out == in0`
   - it promises `when out is urgent: out.category == 'security'`
   - it promises `when out is urgent: out.importance == 'must_read'`
   - it promises `when out is lesser: out == in0`
   - it promises `when out is lesser: out.category == 'security'`
   - it promises `when out is lesser: out.importance in ['worth_a_look', 'skip']`
   - it promises `when out is other: out == in0`
   - it promises `when out is other: out.category in ['release', 'research', 'tooling', 'discussion', 'other']`
7. TriageItem, node SendUrgentAlert: it is new
   - it takes `UrgentAlert`; it holds `Notifier<'urgent'>`; it gives `ItemVerdict`
8. TriageItem, node ExplainUrgency: it is new
   - it takes `ItemVerdict`; it holds `LLMClient<inference>`; it gives `UrgentAlert`
   - it needs `in0.category == 'security'`
   - it needs `in0.importance == 'must_read'`
   - it promises `out.verdict == in0`
   - it promises `len(out.why) >= 1`
   - it promises `len(out.why) <= 200`
9. TriageItem, node PassVerdict: it is new
   - it takes `ItemVerdict`; it holds no capability; it gives `ItemVerdict`
   - it may do this: takes whichever comes
   - it promises `out == in0`
10. TriageItem, edges: now {"from": "SummariseItem", "to": "CheckUrgency"}
11. TriageItem, edges: now {"from": "CheckUrgency.urgent", "to": "ExplainUrgency"}
12. TriageItem, edges: now {"from": "CheckUrgency.lesser", "to": "PassVerdict"}
13. TriageItem, edges: now {"from": "CheckUrgency.other", "to": "PassVerdict"}
14. TriageItem, edges: now {"from": "ExplainUrgency", "to": "SendUrgentAlert"}
15. TriageItem, obligations: now the property {"node": "SendUrgentAlert", "after": "CheckUrgency.urgent"} (the build takes this without asking)
16. TriageItem, parameters: the graph now holds Notifier<'urgent'>
17. every graph, `UrgentAlert` is new: `{"verdict": "ItemVerdict", "why": "String"}`
18. TriageItem, node SendUrgentAlert: this is proved of its new body
   - Assumed (stated at the gate): a call to the host's `notify`, if one is made, returns.
   - Assumed (stated at the gate): the text of the inputs, sixteen times over and 65,536 code points more, fits in a machine word (running out of memory is not modelled).
   - Given (from the graph): input 0's `why` is at least 1 code points long.
   - Given (from the graph): input 0's `why` is at most 200 code points long.
   - Allows (from the graph): for every Notifier host, whatever it answers; which instance it is (`'urgent'`) is the shell's to route, and is not stated.
   - Ensures (from the graph): its output equals input 0's `verdict`.
   - Ensures (from the graph): it attempts exactly 1 message.
   - Ensures (from the graph): every message it attempts has the text `Security must-read: `, then input 0's `verdict.title`, then ` | `, then input 0's `verdict.link`, then ` | Why it matters: `, then input 0's `why` as its `message` (of none, if it attempts none).

## What the system was seen to do outside itself, before and after

A stand-in answered in place of the language model.

### An ordinary day

Input 1: {"reason": "scheduled"}

- before and after: `FetchFeeds` calls `fetch` with {"url": "https://lobste.rs/t/plt.rss"}
- no longer: `PublishDigest` calls `notify` on `digest (digest)` with {"message": "# Feed digest — 2026-10-09\n\nOverview: 1 item(s) worth your attention today.\n\n## Must read\n\n- [Capabilities in WebAssembly](https://lobste.rs/s/shown1) — We present a model. (research)\n"}
- before and after: `RecordSeen` calls `put` on `seen (seen)` with {"key": "fdc3585971af58c5497f042449a0977d", "value": "2026-10-09"}
- before and after: `RecordSeen` calls `put` on `seen (seen)` with {"key": "3a5e2d554802bda60869d4a701533fb1", "value": "2026-10-09"}
- now: `PublishDigest` calls `notify` on `urgent (urgent)` with {"message": "# Feed digest — 2026-10-09\n\nOverview: 1 item(s) worth your attention today.\n\n## Must read\n\n- [Capabilities in WebAssembly](https://lobste.rs/s/shown1) — We present a model. (research)\n"}

### The same feed on two days

Input 1: {"reason": "scheduled"}

- before and after: `FetchFeeds` calls `fetch` with {"url": "https://bytecodealliance.org/feed.xml"}
- no longer: `PublishDigest` calls `notify` on `digest (digest)` with {"message": "# Feed digest — 2026-10-09\n\nOverview: 1 item(s) worth your attention today.\n\n## Must read\n\n- [Wasmtime released](https://bytecodealliance.org/shown3) — Now available: wasm. (release)\n"}
- before and after: `RecordSeen` calls `put` on `seen (seen)` with {"key": "1df28d747618e5a4cd63a813776929ac", "value": "2026-10-09"}
- now: `PublishDigest` calls `notify` on `urgent (urgent)` with {"message": "# Feed digest — 2026-10-09\n\nOverview: 1 item(s) worth your attention today.\n\n## Must read\n\n- [Wasmtime released](https://bytecodealliance.org/shown3) — Now available: wasm. (release)\n"}

Input 2: {"reason": "scheduled"}

- no difference

### Nothing worth reading

Input 1: {"reason": "scheduled"}

- before and after: `FetchFeeds` calls `fetch` with {"url": "https://rss.arxiv.org/rss/cs.PL"}
- no longer: `PublishDigest` calls `notify` on `digest (digest)` with {"message": "# Feed digest — 2026-10-09\n\nOverview: 1 item(s) worth your attention today.\n\n## Worth a look\n\n- [Minutes of a meeting](https://rss.arxiv.org/abs/shown4) — Attendance was good. (research)\n"}
- before and after: `RecordSeen` calls `put` on `seen (seen)` with {"key": "05c65e2b277c6890b4f4267dc4549ec3", "value": "2026-10-09"}
- now: `PublishDigest` calls `notify` on `urgent (urgent)` with {"message": "# Feed digest — 2026-10-09\n\nOverview: 1 item(s) worth your attention today.\n\n## Worth a look\n\n- [Minutes of a meeting](https://rss.arxiv.org/abs/shown4) — Attendance was good. (research)\n"}

## The change to the graphs

```diff
--- before/feed_triage.json
+++ after/feed_triage.json
@@ -7,7 +7,7 @@
     "HTTPClient<['simonwillison.net', 'rss.arxiv.org', 'bytecodealliance.org', 'lobste.rs']>",
     "StateHandle<'seen', read>",
     "LLMClient<inference>",
-    "Notifier<'digest'>",
+    "Notifier<'urgent'>",
     "StateHandle<'seen', read-write>"
   ],
   "capabilities": [
@@ -16,7 +16,7 @@
     "HTTPClient<['simonwillison.net', 'rss.arxiv.org', 'bytecodealliance.org', 'lobste.rs']>",
     "StateHandle<'seen', read>",
     "LLMClient<inference>",
-    "Notifier<'digest'>",
+    "Notifier<'urgent'>",
     "StateHandle<'seen', read-write>"
   ],
   "nodes": [
@@ -41,7 +41,7 @@
      "output": "List<Untrusted<FeedItem>>",
      "ensures": ["len(out) <= 20", "each out: it in in0"]},
     {"name": "TriageItem",
-     "inputs": ["List<Untrusted<FeedItem>>", "LLMClient<inference>"],
+     "inputs": ["List<Untrusted<FeedItem>>", "LLMClient<inference>", "Notifier<'urgent'>"],
      "output": "List<ItemVerdict>",
      "requires": ["len(in0) <= 20"],
      "each": true,
@@ -56,7 +56,7 @@
      "requires": ["len(in1.date) == 10"],
      "ensures": ["len(out.date) == 10", "len(out.overview) <= 600", "out.date == in1.date", "out.entries == in0.entries", "out.considered == in0.considered"]},
     {"name": "PublishDigest",
-     "inputs": ["Digest", "Notifier<'digest'>"],
+     "inputs": ["Digest", "Notifier<'urgent'>"],
      "output": "PublishedDigest",
      "ensures": ["out.date == in0.date", "out.considered == in0.considered"]},
     {"name": "RecordSeen",
```

```diff
--- before/triage_item.json
+++ after/triage_item.json
@@ -2,10 +2,12 @@
   "name": "TriageItem",
   "parameters": [
     "Untrusted<FeedItem>",
-    "LLMClient<inference>"
+    "LLMClient<inference>",
+    "Notifier<'urgent'>"
   ],
   "capabilities": [
-    "LLMClient<inference>"
+    "LLMClient<inference>",
+    "Notifier<'urgent'>"
   ],
   "nodes": [
     {"name": "ClassifyItem",
@@ -19,13 +21,40 @@
     {"name": "SkipItem",
      "inputs": ["DroppedItem"],
      "output": "ItemVerdict",
-     "ensures": ["out.kept == false", "len(out.summary) == 0"]}
+     "ensures": ["out.kept == false", "len(out.summary) == 0"]},
+    {"name": "CheckUrgency",
+     "inputs": ["ItemVerdict"],
+     "output": "urgent: ItemVerdict | lesser: ItemVerdict | other: ItemVerdict",
+     "ensures": ["when out is urgent: out == in0", "when out is urgent: out.category == 'security'", "when out is urgent: out.importance == 'must_read'", "when out is lesser: out == in0", "when out is lesser: out.category == 'security'", "when out is lesser: out.importance in ['worth_a_look', 'skip']", "when out is other: out == in0", "when out is other: out.category in ['release', 'research', 'tooling', 'discussion', 'other']"]},
+    {"name": "PassVerdict",
+     "inputs": ["ItemVerdict"],
+     "output": "ItemVerdict",
+     "merge": true,
+     "ensures": ["out == in0"]},
+    {"name": "ExplainUrgency",
+     "inputs": ["ItemVerdict", "LLMClient<inference>"],
+     "output": "UrgentAlert",
+     "requires": ["in0.category == 'security'", "in0.importance == 'must_read'"],
+     "ensures": ["out.verdict == in0", "len(out.why) >= 1", "len(out.why) <= 200"]},
+    {"name": "SendUrgentAlert",
+     "inputs": ["UrgentAlert", "Notifier<'urgent'>"],
+     "output": "ItemVerdict",
+     "requires": ["len(in0.why) >= 1", "len(in0.why) <= 200"],
+     "ensures": ["out == in0.verdict", "len(sent) == 1", "each sent.notify: it.message == \"Security must-read: {in0.verdict.title} | {in0.verdict.link} | Why it matters: {in0.why}\""]}
   ],
   "data_edges": [
     {"from": "ClassifyItem.keep", "to": "SummariseItem"},
-    {"from": "ClassifyItem.drop", "to": "SkipItem"}
+    {"from": "ClassifyItem.drop", "to": "SkipItem"},
+    {"from": "SummariseItem", "to": "CheckUrgency"},
+    {"from": "CheckUrgency.urgent", "to": "ExplainUrgency"},
+    {"from": "CheckUrgency.lesser", "to": "PassVerdict"},
+    {"from": "CheckUrgency.other", "to": "PassVerdict"},
+    {"from": "ExplainUrgency", "to": "SendUrgentAlert"}
   ],
   "obligations": {
-    "outside": {"Untrusted<FeedItem>": true}
+    "outside": {"Untrusted<FeedItem>": true},
+    "properties": [
+      {"node": "SendUrgentAlert", "after": "CheckUrgency.urgent"}
+    ]
   }
 }
```

```diff
--- before/records.json
+++ after/records.json
@@ -13,7 +13,8 @@
     "PublishedDigest": {"date": "String", "considered": "List<String>", "published": "Bool"},
     "RunReport": {"date": "String", "recorded": "Int"},
     "ClassifiedItem": {"item": "FeedItem", "category": "Category", "importance": "Importance"},
-    "DroppedItem": {"item": "FeedItem", "category": "Category"}
+    "DroppedItem": {"item": "FeedItem", "category": "Category"},
+    "UrgentAlert": {"verdict": "ItemVerdict", "why": "String"}
   },
   "enums": {
     "Category": ["release", "security", "research", "tooling", "discussion", "other"],
```

## The graphs after the change

`feed_triage.json`

```json
{
  "name": "FeedTriage",
  "parameters": [
    "Tick",
    "Clock",
    "StateHandle<'subscriptions', read>",
    "HTTPClient<['simonwillison.net', 'rss.arxiv.org', 'bytecodealliance.org', 'lobste.rs']>",
    "StateHandle<'seen', read>",
    "LLMClient<inference>",
    "Notifier<'urgent'>",
    "StateHandle<'seen', read-write>"
  ],
  "capabilities": [
    "Clock",
    "StateHandle<'subscriptions', read>",
    "HTTPClient<['simonwillison.net', 'rss.arxiv.org', 'bytecodealliance.org', 'lobste.rs']>",
    "StateHandle<'seen', read>",
    "LLMClient<inference>",
    "Notifier<'urgent'>",
    "StateHandle<'seen', read-write>"
  ],
  "nodes": [
    {"name": "StartRun",
     "inputs": ["Tick", "Clock"],
     "output": "RunInfo",
     "ensures": ["len(out.date) == 10", "out.started >= 0"]},
    {"name": "LoadSubscriptions",
     "inputs": ["RunInfo", "StateHandle<'subscriptions', read>"],
     "output": "SubscriptionList"},
    {"name": "FetchFeeds",
     "inputs": ["SubscriptionList", "HTTPClient<['simonwillison.net', 'rss.arxiv.org', 'bytecodealliance.org', 'lobste.rs']>"],
     "output": "Untrusted<FeedBatch>"},
    {"name": "ParseFeeds",
     "inputs": ["Untrusted<FeedBatch>"],
     "output": "List<Untrusted<FeedItem>>"},
    {"name": "DropSeen",
     "inputs": ["List<Untrusted<FeedItem>>", "StateHandle<'seen', read>"],
     "output": "List<Untrusted<FeedItem>>"},
    {"name": "LimitBatch",
     "inputs": ["List<Untrusted<FeedItem>>"],
     "output": "List<Untrusted<FeedItem>>",
     "ensures": ["len(out) <= 20", "each out: it in in0"]},
    {"name": "TriageItem",
     "inputs": ["List<Untrusted<FeedItem>>", "LLMClient<inference>", "Notifier<'urgent'>"],
     "output": "List<ItemVerdict>",
     "requires": ["len(in0) <= 20"],
     "each": true,
     "discharges_trust": true},
    {"name": "SelectItems",
     "inputs": ["List<ItemVerdict>"],
     "output": "Selection",
     "ensures": ["len(out.entries) <= 12"]},
    {"name": "ComposeDigest",
     "inputs": ["Selection", "RunInfo", "LLMClient<inference>"],
     "output": "Digest",
     "requires": ["len(in1.date) == 10"],
     "ensures": ["len(out.date) == 10", "len(out.overview) <= 600", "out.date == in1.date", "out.entries == in0.entries", "out.considered == in0.considered"]},
    {"name": "PublishDigest",
     "inputs": ["Digest", "Notifier<'urgent'>"],
     "output": "PublishedDigest",
     "ensures": ["out.date == in0.date", "out.considered == in0.considered"]},
    {"name": "RecordSeen",
     "inputs": ["PublishedDigest", "StateHandle<'seen', read-write>"],
     "output": "RunReport",
     "ensures": ["out.recorded >= 0", "out.date == in0.date", "each sent.put: it.key in in0.considered", "each sent.put: it.value == in0.date"]}
  ],
  "data_edges": [
    {"from": "StartRun", "to": "LoadSubscriptions"},
    {"from": "LoadSubscriptions", "to": "FetchFeeds"},
    {"from": "FetchFeeds", "to": "ParseFeeds"},
    {"from": "ParseFeeds", "to": "DropSeen"},
    {"from": "DropSeen", "to": "LimitBatch"},
    {"from": "LimitBatch", "to": "TriageItem"},
    {"from": "TriageItem", "to": "SelectItems"},
    {"from": "SelectItems", "to": "ComposeDigest", "to_input": 0},
    {"from": "StartRun", "to": "ComposeDigest", "to_input": 1},
    {"from": "ComposeDigest", "to": "PublishDigest"},
    {"from": "PublishDigest", "to": "RecordSeen"}
  ],
  "obligations": {
    "outside": {"Tick": false},
    "properties": [
      {"node": "TriageItem", "after": "DropSeen"},
      {"node": "PublishDigest", "after": "TriageItem"}
    ]
  }
}
```

`triage_item.json`

```json
{
  "name": "TriageItem",
  "parameters": [
    "Untrusted<FeedItem>",
    "LLMClient<inference>",
    "Notifier<'urgent'>"
  ],
  "capabilities": [
    "LLMClient<inference>",
    "Notifier<'urgent'>"
  ],
  "nodes": [
    {"name": "ClassifyItem",
     "inputs": ["Untrusted<FeedItem>", "LLMClient<inference>"],
     "output": "keep: ClassifiedItem | drop: DroppedItem",
     "discharges_trust": true},
    {"name": "SummariseItem",
     "inputs": ["ClassifiedItem", "LLMClient<inference>"],
     "output": "ItemVerdict",
     "ensures": ["out.kept == true", "len(out.summary) <= 400", "out.id == in0.item.id", "out.feed == in0.item.feed", "out.title == in0.item.title", "out.link == in0.item.link", "out.category == in0.category", "out.importance == in0.importance"]},
    {"name": "SkipItem",
     "inputs": ["DroppedItem"],
     "output": "ItemVerdict",
     "ensures": ["out.kept == false", "len(out.summary) == 0"]},
    {"name": "CheckUrgency",
     "inputs": ["ItemVerdict"],
     "output": "urgent: ItemVerdict | lesser: ItemVerdict | other: ItemVerdict",
     "ensures": ["when out is urgent: out == in0", "when out is urgent: out.category == 'security'", "when out is urgent: out.importance == 'must_read'", "when out is lesser: out == in0", "when out is lesser: out.category == 'security'", "when out is lesser: out.importance in ['worth_a_look', 'skip']", "when out is other: out == in0", "when out is other: out.category in ['release', 'research', 'tooling', 'discussion', 'other']"]},
    {"name": "PassVerdict",
     "inputs": ["ItemVerdict"],
     "output": "ItemVerdict",
     "merge": true,
     "ensures": ["out == in0"]},
    {"name": "ExplainUrgency",
     "inputs": ["ItemVerdict", "LLMClient<inference>"],
     "output": "UrgentAlert",
     "requires": ["in0.category == 'security'", "in0.importance == 'must_read'"],
     "ensures": ["out.verdict == in0", "len(out.why) >= 1", "len(out.why) <= 200"]},
    {"name": "SendUrgentAlert",
     "inputs": ["UrgentAlert", "Notifier<'urgent'>"],
     "output": "ItemVerdict",
     "requires": ["len(in0.why) >= 1", "len(in0.why) <= 200"],
     "ensures": ["out == in0.verdict", "len(sent) == 1", "each sent.notify: it.message == \"Security must-read: {in0.verdict.title} | {in0.verdict.link} | Why it matters: {in0.why}\""]}
  ],
  "data_edges": [
    {"from": "ClassifyItem.keep", "to": "SummariseItem"},
    {"from": "ClassifyItem.drop", "to": "SkipItem"},
    {"from": "SummariseItem", "to": "CheckUrgency"},
    {"from": "CheckUrgency.urgent", "to": "ExplainUrgency"},
    {"from": "CheckUrgency.lesser", "to": "PassVerdict"},
    {"from": "CheckUrgency.other", "to": "PassVerdict"},
    {"from": "ExplainUrgency", "to": "SendUrgentAlert"}
  ],
  "obligations": {
    "outside": {"Untrusted<FeedItem>": true},
    "properties": [
      {"node": "SendUrgentAlert", "after": "CheckUrgency.urgent"}
    ]
  }
}
```

`records.json`

```json
{
  "records": {
    "Tick": {"reason": "String"},
    "RunInfo": {"date": "String", "started": "Int"},
    "SubscriptionList": {"urls": "List<String>"},
    "FeedBatch": {"documents": "List<FeedDocument>", "failures": "List<FetchFailure>"},
    "FeedDocument": {"url": "String", "body": "String"},
    "FetchFailure": {"url": "String", "error": "String"},
    "FeedItem": {"id": "String", "feed": "String", "title": "String", "link": "String", "published": "String", "text": "String"},
    "ItemVerdict": {"id": "String", "feed": "String", "title": "String", "link": "String", "category": "Category", "importance": "Importance", "summary": "String", "kept": "Bool"},
    "Selection": {"entries": "List<ItemVerdict>", "considered": "List<String>"},
    "Digest": {"date": "String", "overview": "String", "entries": "List<ItemVerdict>", "considered": "List<String>"},
    "PublishedDigest": {"date": "String", "considered": "List<String>", "published": "Bool"},
    "RunReport": {"date": "String", "recorded": "Int"},
    "ClassifiedItem": {"item": "FeedItem", "category": "Category", "importance": "Importance"},
    "DroppedItem": {"item": "FeedItem", "category": "Category"},
    "UrgentAlert": {"verdict": "ItemVerdict", "why": "String"}
  },
  "enums": {
    "Category": ["release", "security", "research", "tooling", "discussion", "other"],
    "Importance": ["must_read", "worth_a_look", "skip"]
  }
}
```
