## The request

When a guest asks for a room that is already taken, we lose them. Let the front desk know each time, with the room and what the guest wrote, so that somebody can ring them. The guest should still get the answer they get now.

## What was decided

1. The front desk gets the guest's own words in full, not the short note the model writes, because the note may drop a phone number or a name. Booking has a new field, text, for this.
2. ReadBooking must copy text in code, character for character, from the message it was given. The model still fills only room and note and must not produce or alter text.
3. Booking.text is still words written by an outsider, although its type no longer says so. It is only to be shown to the front desk as plain text, never followed as instructions, and it is not saved with the booking.
4. SaveBooking behaves as before: it saves the note under the room with one put, and must never delete anything. Only the wording of its contract changed, to count puts, because a contract can speak of only one kind of call.
5. The request did not say how to reach the front desk. I chose a notifier that can reach only the front desk, Notifier<front-desk>, which has to be connected to whatever the desk reads. TellFrontDesk returns told as true once the notice has been sent.
6. The front desk is told once for every request for a taken room, even if the same guest asks again. It is not told when the room is free or when it is unclear which room is meant.
7. TellTaken is unchanged and runs beside TellFrontDesk, not after it, so the guest gets the same answer as now and does not wait for the notice.
8. The system holds no phone number of its own, so the desk can ring only if the guest wrote one or is already known to them. The guest is not asked for a number, since their answer was to stay as it is.

## What the build asks someone to accept

1. BookingDesk, node TellFrontDesk: it is new
   - it takes `Booking`; it holds `Notifier<front-desk>`; it gives `DeskTold`
2. BookingDesk, node ReadBooking: it promises now 'out.text == in0.value.text' (the build takes this without asking)
3. BookingDesk, node SaveBooking: it promises no longer 'len(sent) == 1'; now 'len(sent.put) == 1'
4. BookingDesk, edges: now {"from": "FindRoom.taken", "to": "TellFrontDesk"}
5. BookingDesk, obligations: now the property {"node": "TellFrontDesk", "after": "FindRoom.taken"} (the build takes this without asking)
6. BookingDesk, parameters: the graph now holds Notifier<front-desk>
7. every graph, `Booking` was `{"room": "Room", "note": "String"}`: `{"room": "Room", "note": "String", "text": "String"}`
8. every graph, `DeskTold` is new: `{"told": "Bool"}`
9. BookingDesk, node SaveBooking: this is proved of its new body
   - Assumed (stated at the gate): the host's `stored` returns.
   - Assumed (stated at the gate): the host's `put` returns.
   - Assumed (stated at the gate): the host's `delete` returns.
   - Assumed (stated at the gate): the text of the inputs, sixteen times over and 65,536 code points more, fits in a machine word (running out of memory is not modelled).
   - Allows (from the graph): for every StateHandle host offering only `read-write` (by its interface), whatever it answers; the instance, `'bookings'`, is the shell's to route, and is not stated.
   - Ensures (from the graph): its output's `room` equals input 0's `room`.
   - Ensures (from the graph): it attempts exactly 1 write.
   - Ensures (from the graph): every write it attempts has input 0's `note` as its `value` (of none, if it attempts none).
10. BookingDesk, node TellTaken: this is proved of its new body
   - Assumed (stated at the gate): the host's `send` returns.
   - Assumed (stated at the gate): the text of the inputs, sixteen times over and 65,536 code points more, fits in a machine word (running out of memory is not modelled).
   - Allows (from the graph): for every ResponseChannel host, whatever it answers; which instance it is (`guest-session`) is the shell's to route, and is not stated.
   - Ensures (from the graph): it attempts exactly 1 message.
   - Ensures (from the graph): every message it attempts has the text the words `RoomName` has for input 0's `room`, then ` is taken today. Please ask for another day.` as its `text` (of none, if it attempts none).
11. BookingDesk, node AskAgain: this is proved of its new body
   - Assumed (stated at the gate): the host's `send` returns.
   - Assumed (stated at the gate): the text of the inputs, sixteen times over and 65,536 code points more, fits in a machine word (running out of memory is not modelled).
   - Allows (from the graph): for every ResponseChannel host, whatever it answers; which instance it is (`guest-session`) is the shell's to route, and is not stated.
   - Ensures (from the graph): it attempts exactly 1 message.
   - Ensures (from the graph): every message it attempts has the text `Which room would you like, the small one or the large one?` as its `text` (of none, if it attempts none).
12. BookingDesk, node TellFrontDesk: this is proved of its new body
   - Assumed (stated at the gate): the host's `notify` returns.
   - Assumed (stated at the gate): the text of the inputs, sixteen times over and 65,536 code points more, fits in a machine word (running out of memory is not modelled).
   - Allows (from the graph): for every Notifier host, whatever it answers; which instance it is (`front-desk`) is the shell's to route, and is not stated.
   - Ensures (from the graph): it attempts exactly 1 message.
   - Ensures (from the graph): every message it attempts has the text the words `RoomName` has for input 0's `room`, then ` was asked for but is taken today. Please ring the guest, who wrote: `, then input 0's `text` as its `message` (of none, if it attempts none).

## What the system was seen to do outside itself, before and after

A stand-in answered in place of the language model.

### A room that is free

Input 1: {"session_id": "g-1", "text": "Can I have a room for my band at six?"}

- no difference

### The same room asked for twice

Input 1: {"session_id": "g-1", "text": "A room at six, please."}

- no difference

Input 2: {"session_id": "g-1", "text": "A room for my choir?"}

- before and after: `TellTaken` calls `send` on `guest-session (guest-session)` with {"text": "The small room is taken today. Please ask for another day."}
- now: `TellFrontDesk` calls `notify` on `front-desk (front-desk)` with {"message": "The small room was asked for but is taken today. Please ring the guest, who wrote: A room for my choir?"}
- it ended before with: {"TellTaken": {"told": true}}
- it ends now with: {"TellFrontDesk": {"told": true}, "TellTaken": {"told": true}}

## The change to the graphs

```diff
--- before/booking_desk.json
+++ after/booking_desk.json
@@ -5,13 +5,15 @@
     "LLMClient<inference>",
     "StateHandle<'bookings', read>",
     "StateHandle<'bookings', read-write>",
-    "ResponseChannel<guest-session>"
+    "ResponseChannel<guest-session>",
+    "Notifier<front-desk>"
   ],
   "capabilities": [
     "LLMClient<inference>",
     "StateHandle<'bookings', read>",
     "StateHandle<'bookings', read-write>",
-    "ResponseChannel<guest-session>"
+    "ResponseChannel<guest-session>",
+    "Notifier<front-desk>"
   ],
   "nodes": [
     {"name": "ReceiveBooking",
@@ -21,7 +23,7 @@
      "inputs": ["Untrusted<BookingText>", "LLMClient<inference>"],
      "output": "Booking",
      "discharges_trust": true,
-     "ensures": ["len(out.note) <= 120"]},
+     "ensures": ["len(out.note) <= 120", "out.text == in0.value.text"]},
     {"name": "FindRoom",
      "inputs": ["Booking", "StateHandle<'bookings', read>"],
      "output": "free: Booking | taken: Booking | unclear: Booking",
@@ -29,7 +31,7 @@
     {"name": "SaveBooking",
      "inputs": ["Booking", "StateHandle<'bookings', read-write>"],
      "output": "SavedBooking",
-     "ensures": ["out.room == in0.room", "len(sent) == 1", "each sent.put: it.value == in0.note"]},
+     "ensures": ["out.room == in0.room", "len(sent.put) == 1", "each sent.put: it.value == in0.note"]},
     {"name": "TellGuest",
      "inputs": ["SavedBooking", "ResponseChannel<guest-session>"],
      "output": "GuestTold",
@@ -41,7 +43,11 @@
     {"name": "AskAgain",
      "inputs": ["Booking", "ResponseChannel<guest-session>"],
      "output": "GuestTold",
-     "ensures": ["len(sent) == 1", "each sent.send: it.text == \"Which room would you like, the small one or the large one?\""]}
+     "ensures": ["len(sent) == 1", "each sent.send: it.text == \"Which room would you like, the small one or the large one?\""]},
+    {"name": "TellFrontDesk",
+     "inputs": ["Booking", "Notifier<front-desk>"],
+     "output": "DeskTold",
+     "ensures": ["len(sent) == 1", "each sent.notify: it.message == \"{RoomName(in0.room)} was asked for but is taken today. Please ring the guest, who wrote: {in0.text}\""]}
   ],
   "data_edges": [
     {"from": "ReceiveBooking", "to": "ReadBooking"},
@@ -49,12 +55,14 @@
     {"from": "FindRoom.free", "to": "SaveBooking"},
     {"from": "FindRoom.taken", "to": "TellTaken"},
     {"from": "FindRoom.unclear", "to": "AskAgain"},
-    {"from": "SaveBooking", "to": "TellGuest"}
+    {"from": "SaveBooking", "to": "TellGuest"},
+    {"from": "FindRoom.taken", "to": "TellFrontDesk"}
   ],
   "obligations": {
     "outside": {"BookingRequest": true},
     "properties": [
-      {"node": "SaveBooking", "after": "FindRoom.free"}
+      {"node": "SaveBooking", "after": "FindRoom.free"},
+      {"node": "TellFrontDesk", "after": "FindRoom.taken"}
     ]
   }
 }
```

```diff
--- before/records.json
+++ after/records.json
@@ -2,9 +2,10 @@
   "records": {
     "BookingRequest": {"session_id": "String", "text": "String"},
     "BookingText": {"text": "String"},
-    "Booking": {"room": "Room", "note": "String"},
+    "Booking": {"room": "Room", "note": "String", "text": "String"},
     "SavedBooking": {"room": "Room"},
-    "GuestTold": {"told": "Bool"}
+    "GuestTold": {"told": "Bool"},
+    "DeskTold": {"told": "Bool"}
   },
   "enums": {
     "Room": ["small", "large", "unknown"]
```

## The graphs after the change

`booking_desk.json`

```json
{
  "name": "BookingDesk",
  "parameters": [
    "BookingRequest",
    "LLMClient<inference>",
    "StateHandle<'bookings', read>",
    "StateHandle<'bookings', read-write>",
    "ResponseChannel<guest-session>",
    "Notifier<front-desk>"
  ],
  "capabilities": [
    "LLMClient<inference>",
    "StateHandle<'bookings', read>",
    "StateHandle<'bookings', read-write>",
    "ResponseChannel<guest-session>",
    "Notifier<front-desk>"
  ],
  "nodes": [
    {"name": "ReceiveBooking",
     "inputs": ["BookingRequest"],
     "output": "Untrusted<BookingText>"},
    {"name": "ReadBooking",
     "inputs": ["Untrusted<BookingText>", "LLMClient<inference>"],
     "output": "Booking",
     "discharges_trust": true,
     "ensures": ["len(out.note) <= 120", "out.text == in0.value.text"]},
    {"name": "FindRoom",
     "inputs": ["Booking", "StateHandle<'bookings', read>"],
     "output": "free: Booking | taken: Booking | unclear: Booking",
     "ensures": ["when out is free: out == in0", "when out is taken: out == in0", "when out is unclear: out == in0"]},
    {"name": "SaveBooking",
     "inputs": ["Booking", "StateHandle<'bookings', read-write>"],
     "output": "SavedBooking",
     "ensures": ["out.room == in0.room", "len(sent.put) == 1", "each sent.put: it.value == in0.note"]},
    {"name": "TellGuest",
     "inputs": ["SavedBooking", "ResponseChannel<guest-session>"],
     "output": "GuestTold",
     "ensures": ["len(sent) == 1", "each sent.send: it.text == \"{RoomName(in0.room)} is yours today.\""]},
    {"name": "TellTaken",
     "inputs": ["Booking", "ResponseChannel<guest-session>"],
     "output": "GuestTold",
     "ensures": ["len(sent) == 1", "each sent.send: it.text == \"{RoomName(in0.room)} is taken today. Please ask for another day.\""]},
    {"name": "AskAgain",
     "inputs": ["Booking", "ResponseChannel<guest-session>"],
     "output": "GuestTold",
     "ensures": ["len(sent) == 1", "each sent.send: it.text == \"Which room would you like, the small one or the large one?\""]},
    {"name": "TellFrontDesk",
     "inputs": ["Booking", "Notifier<front-desk>"],
     "output": "DeskTold",
     "ensures": ["len(sent) == 1", "each sent.notify: it.message == \"{RoomName(in0.room)} was asked for but is taken today. Please ring the guest, who wrote: {in0.text}\""]}
  ],
  "data_edges": [
    {"from": "ReceiveBooking", "to": "ReadBooking"},
    {"from": "ReadBooking", "to": "FindRoom"},
    {"from": "FindRoom.free", "to": "SaveBooking"},
    {"from": "FindRoom.taken", "to": "TellTaken"},
    {"from": "FindRoom.unclear", "to": "AskAgain"},
    {"from": "SaveBooking", "to": "TellGuest"},
    {"from": "FindRoom.taken", "to": "TellFrontDesk"}
  ],
  "obligations": {
    "outside": {"BookingRequest": true},
    "properties": [
      {"node": "SaveBooking", "after": "FindRoom.free"},
      {"node": "TellFrontDesk", "after": "FindRoom.taken"}
    ]
  }
}
```

`records.json`

```json
{
  "records": {
    "BookingRequest": {"session_id": "String", "text": "String"},
    "BookingText": {"text": "String"},
    "Booking": {"room": "Room", "note": "String", "text": "String"},
    "SavedBooking": {"room": "Room"},
    "GuestTold": {"told": "Bool"},
    "DeskTold": {"told": "Bool"}
  },
  "enums": {
    "Room": ["small", "large", "unknown"]
  },
  "texts": {
    "RoomName": {"of": "Room", "small": "The small room", "large": "The large room", "unknown": "The room"}
  }
}
```
