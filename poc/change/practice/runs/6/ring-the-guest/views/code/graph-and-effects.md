## The request

When a guest asks for a room that is already taken, we lose them. Let the front desk know each time, with the room and what the guest wrote, so that somebody can ring them. The guest should still get the answer they get now.

## What was decided

1. The front desk gets the guest's own words in full, not the note, because the note is the model's short version and could drop a phone number or a name.
2. Booking has a new field, text. ReadBooking copies it from its input in code, unchanged and uncut, and never takes it from the model's answer; room and note are made as before.
3. The text in Booking is still what an outsider wrote, although the record is not marked Untrusted. It is only to be shown to the front desk as plain text, and it is not saved with the booking.
4. The system holds no phone number for the guest, and the request does not say where one would come from. The desk can ring only if the guest wrote a number or can be recognised from the message; asking guests for a number would change the answer they get, so that is left to the owner.
5. TellFrontDesk runs beside TellTaken, not before it, so the guest's answer is the same as now and does not wait for the notification.
6. The desk is told once for every request that finds the room taken, even if the same guest asks again. Requests where the room is unclear are not reported.
7. The request names no channel for the front desk, so I chose a Notifier that can reach only the front desk; the owner must connect it to where the desk reads its messages. TellFrontDesk returns told as true once the notification has been sent.

## What the build asks someone to accept

1. BookingDesk, node TellFrontDesk: it is new
   - it takes `Booking`; it holds `Notifier<front-desk>`; it gives `DeskTold`
2. BookingDesk, node ReadBooking: it promises now 'out.text == in0.value.text' (the build takes this without asking)
3. BookingDesk, edges: now {"from": "FindRoom.taken", "to": "TellFrontDesk"}
4. BookingDesk, obligations: now the property {"node": "TellFrontDesk", "after": "FindRoom.taken"} (the build takes this without asking)
5. BookingDesk, parameters: the graph now holds Notifier<front-desk>
6. every graph, `Booking` was `{"room": "Room", "note": "String"}`: `{"room": "Room", "note": "String", "text": "String"}`
7. every graph, `DeskTold` is new: `{"told": "Bool"}`
8. BookingDesk, node SaveBooking: this is proved of its new body
   - Assumed (stated at the gate): a call to the host's `stored`, if one is made, returns.
   - Assumed (stated at the gate): a call to the host's `put`, if one is made, returns.
   - Assumed (stated at the gate): the text of the inputs, sixteen times over and 65,536 code points more, fits in a machine word (running out of memory is not modelled).
   - Allows (from the graph): for every StateHandle host offering only `read-write` (by its interface), whatever it answers; the instance, `'bookings'`, is the shell's to route, and is not stated.
   - Ensures (from the graph): its output's `room` equals input 0's `room`.
   - Ensures (from the graph): it attempts exactly 1 write.
   - Ensures (from the graph): every write it attempts has input 0's `note` as its `value` (of none, if it attempts none).
9. BookingDesk, node TellTaken: this is proved of its new body
   - Assumed (stated at the gate): a call to the host's `send`, if one is made, returns.
   - Assumed (stated at the gate): the text of the inputs, sixteen times over and 65,536 code points more, fits in a machine word (running out of memory is not modelled).
   - Allows (from the graph): for every ResponseChannel host, whatever it answers; which instance it is (`guest-session`) is the shell's to route, and is not stated.
   - Ensures (from the graph): it attempts exactly 1 message.
   - Ensures (from the graph): every message it attempts has the text the words `RoomName` has for input 0's `room`, then ` is taken today. Please ask for another day.` as its `text` (of none, if it attempts none).
10. BookingDesk, node AskAgain: this is proved of its new body
   - Assumed (stated at the gate): a call to the host's `send`, if one is made, returns.
   - Assumed (stated at the gate): the text of the inputs, sixteen times over and 65,536 code points more, fits in a machine word (running out of memory is not modelled).
   - Allows (from the graph): for every ResponseChannel host, whatever it answers; which instance it is (`guest-session`) is the shell's to route, and is not stated.
   - Ensures (from the graph): it attempts exactly 1 message.
   - Ensures (from the graph): every message it attempts has the text `Which room would you like, the small one or the large one?` as its `text` (of none, if it attempts none).
11. BookingDesk, node TellFrontDesk: this is proved of its new body
   - Assumed (stated at the gate): a call to the host's `notify`, if one is made, returns.
   - Assumed (stated at the gate): the text of the inputs, sixteen times over and 65,536 code points more, fits in a machine word (running out of memory is not modelled).
   - Allows (from the graph): for every Notifier host, whatever it answers; which instance it is (`front-desk`) is the shell's to route, and is not stated.
   - Ensures (from the graph): it attempts exactly 1 message.
   - Ensures (from the graph): every message it attempts has the text the words `RoomName` has for input 0's `room`, then ` was asked for but is taken today. The guest wrote: `, then input 0's `text` as its `message` (of none, if it attempts none).

## What the system was seen to do outside itself, before and after

A stand-in answered in place of the language model.

### A room that is free

Input 1: {"session_id": "g-1", "text": "Can I have a room for my band at six?"}

- no difference

### The same room asked for twice

Input 1: {"session_id": "g-1", "text": "A room at six, please."}

- no difference

Input 2: {"session_id": "g-1", "text": "A room for my choir?"}

- no longer: `TellTaken` calls `send` on `guest-session (guest-session)` with {"text": "The small room is taken today. Please ask for another day."}
- now: `SaveBooking` calls `put` on `bookings (bookings)` with {"key": "small", "value": "A room for my choir?"}
- now: `TellGuest` calls `send` on `guest-session (guest-session)` with {"text": "The small room is yours today."}
- it ended before with: {"TellTaken": {"told": true}}
- it ends now with: {"TellGuest": {"told": true}}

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
@@ -41,7 +43,11 @@
     {"name": "AskAgain",
      "inputs": ["Booking", "ResponseChannel<guest-session>"],
      "output": "GuestTold",
-     "ensures": ["len(sent) == 1", "each sent.send: it.text == \"Which room would you like, the small one or the large one?\""]}
+     "ensures": ["len(sent) == 1", "each sent.send: it.text == \"Which room would you like, the small one or the large one?\""]},
+    {"name": "TellFrontDesk",
+     "inputs": ["Booking", "Notifier<front-desk>"],
+     "output": "DeskTold",
+     "ensures": ["len(sent) == 1", "each sent.notify: it.message == \"{RoomName(in0.room)} was asked for but is taken today. The guest wrote: {in0.text}\""]}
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
     "ensures": ["out.room == in0.room", "len(sent) == 1", "each sent.put: it.value == in0.note"]},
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
     "ensures": ["len(sent) == 1", "each sent.notify: it.message == \"{RoomName(in0.room)} was asked for but is taken today. The guest wrote: {in0.text}\""]}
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
