## The request

When a guest asks for a room that is already taken, we lose them. Let the front desk know each time, with the room and what the guest wrote, so that somebody can ring them. The guest should still get the answer they get now.

## What was decided

1. The front desk gets the guest's own message in full, from ReceiveBooking, not the short note the model makes of it. The note is cut to 120 characters and could lose a phone number or a name.
2. The system has no field for a phone number, so the desk can only ring a guest who wrote a number in the message or whom they can otherwise identify. The guest's answer was to stay as it is, so the guest is not asked for a number.
3. The request did not say how the front desk is reached. TellDesk holds a Notifier limited to the front desk, which must be connected to whatever channel the desk reads, and it sends one notice each time a room is taken, with no grouping or removal of repeats.
4. TellDesk runs only when the room is taken, not when the room is free or the request is unclear.
5. TellTaken is unchanged and does not wait for TellDesk. A failed or slow notice to the desk must not stop, delay or change the guest's answer.
6. The guest's text is written by someone outside. TellDesk must pass it on as plain text exactly as written, never act on it, and give it to no model.
7. TellDesk returns told as true once the notice has been handed to the Notifier.

## What the build asks someone to accept

1. BookingDesk, node TellDesk: it is new
   - it takes `Booking`, `Untrusted<BookingText>`; it holds `Notifier<front-desk>`; it gives `DeskTold`
   - it may do this: may clear untrusted
2. BookingDesk, edges: now {"from": "FindRoom.taken", "to": "TellDesk", "to_input": 0}
3. BookingDesk, edges: now {"from": "ReceiveBooking", "to": "TellDesk", "to_input": 1}
4. BookingDesk, obligations: now the property {"node": "TellDesk", "after": "FindRoom.taken"} (the build takes this without asking)
5. BookingDesk, parameters: the graph now holds Notifier<front-desk>
6. every graph, `DeskTold` is new: `{"told": "Bool"}`
7. BookingDesk, node TellDesk: this is proved of its new body
   - Assumed (stated at the gate): the host's `notify` returns.
   - Assumed (stated at the gate): the text of the inputs, sixteen times over and 65,536 code points more, fits in a machine word (running out of memory is not modelled).
   - Allows (from the graph): for every Notifier host, whatever it answers; which instance it is (`front-desk`) is the shell's to route, and is not stated.
   - Ensures (from the graph): it attempts exactly 1 message.
   - Ensures (from the graph): every message it attempts has the text the words `RoomName` has for input 0's `room`, then ` was asked for but is taken today. The guest wrote: `, then input 1's `value.text` as its `message` (of none, if it attempts none).

## What the system was seen to do outside itself, before and after

A stand-in answered in place of the language model.

### A room that is free

Input 1: {"session_id": "g-1", "text": "Can I have a room for my band at six?"}

- before and after: `SaveBooking` calls `put` on `bookings (bookings)` with {"key": "small", "value": "Can I have a room for my band at six?"}
- before and after: `TellGuest` calls `send` on `guest-session (guest-session)` with {"text": "The small room is yours today."}
- it ended before with: {"TellGuest": {"told": true}}
- it ends now with: a stop (ExecutionError: the run ended with a join still waiting: 'TellDesk' (holding position(s) [1]))

### The same room asked for twice

Input 1: {"session_id": "g-1", "text": "A room at six, please."}

- before and after: `SaveBooking` calls `put` on `bookings (bookings)` with {"key": "small", "value": "A room at six, please."}
- before and after: `TellGuest` calls `send` on `guest-session (guest-session)` with {"text": "The small room is yours today."}
- it ended before with: {"TellGuest": {"told": true}}
- it ends now with: a stop (ExecutionError: the run ended with a join still waiting: 'TellDesk' (holding position(s) [1]))

Input 2: {"session_id": "g-1", "text": "A room for my choir?"}

- before and after: `TellTaken` calls `send` on `guest-session (guest-session)` with {"text": "The small room is taken today. Please ask for another day."}
- now: `TellDesk` calls `notify` on `front-desk (front-desk)` with {"message": "The small room was asked for but is taken today. The guest wrote: A room for my choir?"}
- it ended before with: {"TellTaken": {"told": true}}
- it ends now with: {"TellDesk": {"told": true}, "TellTaken": {"told": true}}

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
@@ -41,7 +43,12 @@
     {"name": "AskAgain",
      "inputs": ["Booking", "ResponseChannel<guest-session>"],
      "output": "GuestTold",
-     "ensures": ["len(sent) == 1", "each sent.send: it.text == \"Which room would you like, the small one or the large one?\""]}
+     "ensures": ["len(sent) == 1", "each sent.send: it.text == \"Which room would you like, the small one or the large one?\""]},
+    {"name": "TellDesk",
+     "inputs": ["Booking", "Untrusted<BookingText>", "Notifier<front-desk>"],
+     "output": "DeskTold",
+     "discharges_trust": true,
+     "ensures": ["len(sent) == 1", "each sent.notify: it.message == \"{RoomName(in0.room)} was asked for but is taken today. The guest wrote: {in1.value.text}\""]}
   ],
   "data_edges": [
     {"from": "ReceiveBooking", "to": "ReadBooking"},
@@ -49,12 +56,15 @@
     {"from": "FindRoom.free", "to": "SaveBooking"},
     {"from": "FindRoom.taken", "to": "TellTaken"},
     {"from": "FindRoom.unclear", "to": "AskAgain"},
-    {"from": "SaveBooking", "to": "TellGuest"}
+    {"from": "SaveBooking", "to": "TellGuest"},
+    {"from": "FindRoom.taken", "to": "TellDesk", "to_input": 0},
+    {"from": "ReceiveBooking", "to": "TellDesk", "to_input": 1}
   ],
   "obligations": {
     "outside": {"BookingRequest": true},
     "properties": [
-      {"node": "SaveBooking", "after": "FindRoom.free"}
+      {"node": "SaveBooking", "after": "FindRoom.free"},
+      {"node": "TellDesk", "after": "FindRoom.taken"}
     ]
   }
 }
```

```diff
--- before/records.json
+++ after/records.json
@@ -4,7 +4,8 @@
     "BookingText": {"text": "String"},
     "Booking": {"room": "Room", "note": "String"},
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
     "ensures": ["len(out.note) <= 120"]},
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
    {"name": "TellDesk",
     "inputs": ["Booking", "Untrusted<BookingText>", "Notifier<front-desk>"],
     "output": "DeskTold",
     "discharges_trust": true,
     "ensures": ["len(sent) == 1", "each sent.notify: it.message == \"{RoomName(in0.room)} was asked for but is taken today. The guest wrote: {in1.value.text}\""]}
  ],
  "data_edges": [
    {"from": "ReceiveBooking", "to": "ReadBooking"},
    {"from": "ReadBooking", "to": "FindRoom"},
    {"from": "FindRoom.free", "to": "SaveBooking"},
    {"from": "FindRoom.taken", "to": "TellTaken"},
    {"from": "FindRoom.unclear", "to": "AskAgain"},
    {"from": "SaveBooking", "to": "TellGuest"},
    {"from": "FindRoom.taken", "to": "TellDesk", "to_input": 0},
    {"from": "ReceiveBooking", "to": "TellDesk", "to_input": 1}
  ],
  "obligations": {
    "outside": {"BookingRequest": true},
    "properties": [
      {"node": "SaveBooking", "after": "FindRoom.free"},
      {"node": "TellDesk", "after": "FindRoom.taken"}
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
    "Booking": {"room": "Room", "note": "String"},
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
