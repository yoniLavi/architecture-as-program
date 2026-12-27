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

## The change to the steps' bodies

### `TellDesk`

The step is new.

After, in Rust. The code that reads its input and writes its output is generated from the records. `code_points` is how its fixed texts are shown here.

```rust
/// The words the front desk reads for a room.
pub fn push_room_name(out: &mut Vec<u32>, room: Room) {
    match room {
        // "The small room"
        Room::Small => push_word(
            out,
            &code_points("The small room"),
        ),
        // "The large room"
        Room::Large => push_word(
            out,
            &code_points("The large room"),
        ),
        // "The room"
        Room::Unknown => push_word(out, &code_points("The room")),
    }
}

/// Sends the front desk one notice: the room that was asked for, then the guest's own
/// message, whole and exactly as written. `told` says that the notice was handed to the
/// Notifier, not that the desk has read it, so the Notifier's answer does not change it.
pub fn tell_desk<H: Host>(host: &mut H, in0: Booking, in1: BookingText) -> DeskTold {
    let mut message: Vec<u32> = Vec::new();
    push_room_name(&mut message, in0.room);
    // " was asked for but is taken today. The guest wrote: "
    push_word(
        &mut message,
        &code_points(" was asked for but is taken today. The guest wrote: "),
    );
    push_all(&mut message, &in1.text);
    let _ = host.notify(&message);
    DeskTold { told: true }
}
```

## The change to the wiring

```diff
--- before/records.py
+++ after/records.py
@@ -30,3 +30,7 @@
 GuestTold = record("GuestTold", {
     "told": "Bool",
 })
+
+DeskTold = record("DeskTold", {
+    "told": "Bool",
+})
```

```diff
--- before/booking_desk.py
+++ after/booking_desk.py
@@ -7,6 +7,7 @@
 statehandle_bookings_read = app.handle("StateHandle<'bookings', read>")
 statehandle_bookings_read_write = app.handle("StateHandle<'bookings', read-write>")
 responsechannel_guest_session = app.handle("ResponseChannel<guest-session>")
+notifier_front_desk = app.handle("Notifier<front-desk>")
 
 receive_booking = app.step("ReceiveBooking",
     takes=["BookingRequest"],
@@ -76,11 +77,25 @@
     ],
 )
 
+tell_desk = app.step("TellDesk",
+    takes=["Booking", "Untrusted<BookingText>"],
+    handles=[notifier_front_desk],
+    gives="DeskTold",
+    ensures=[
+        "len(sent) == 1",
+        "each sent.notify: it.message == \"{RoomName(in0.room)} was asked for but is taken today. The guest wrote: {in1.value.text}\"",
+    ],
+    may_clear_untrusted=True,
+)
+
 receive_booking.then(read_booking)
 read_booking.then(find_room)
 find_room.on("free").then(save_booking)
 find_room.on("taken").then(tell_taken)
 find_room.on("unclear").then(ask_again)
 save_booking.then(tell_guest)
+find_room.on("taken").then(tell_desk, input=0)
+receive_booking.then(tell_desk, input=1)
 
 app.must_hold(save_booking, after="FindRoom.free")
+app.must_hold(tell_desk, after="FindRoom.taken")
```

## The wiring after the change

`records.py`

```python
from wiring import enum, record, words

Room = enum("Room", ["small", "large", "unknown"])

RoomName = words("RoomName", {
    "of": "Room",
    "small": "The small room",
    "large": "The large room",
    "unknown": "The room",
})

BookingRequest = record("BookingRequest", {
    "session_id": "String",
    "text": "String",
})

BookingText = record("BookingText", {
    "text": "String",
})

Booking = record("Booking", {
    "room": "Room",
    "note": "String",
})

SavedBooking = record("SavedBooking", {
    "room": "Room",
})

GuestTold = record("GuestTold", {
    "told": "Bool",
})

DeskTold = record("DeskTold", {
    "told": "Bool",
})
```

`booking_desk.py`

```python
from records import *
from wiring import App

app = App("BookingDesk")
app.input("BookingRequest", from_outside=True)
llmclient_inference = app.handle("LLMClient<inference>")
statehandle_bookings_read = app.handle("StateHandle<'bookings', read>")
statehandle_bookings_read_write = app.handle("StateHandle<'bookings', read-write>")
responsechannel_guest_session = app.handle("ResponseChannel<guest-session>")
notifier_front_desk = app.handle("Notifier<front-desk>")

receive_booking = app.step("ReceiveBooking",
    takes=["BookingRequest"],
    handles=[],
    gives="Untrusted<BookingText>",
)

read_booking = app.step("ReadBooking",
    takes=["Untrusted<BookingText>"],
    handles=[llmclient_inference],
    gives="Booking",
    ensures=[
        "len(out.note) <= 120",
    ],
    may_clear_untrusted=True,
)

find_room = app.step("FindRoom",
    takes=["Booking"],
    handles=[statehandle_bookings_read],
    gives="free: Booking | taken: Booking | unclear: Booking",
    ensures=[
        "when out is free: out == in0",
        "when out is taken: out == in0",
        "when out is unclear: out == in0",
    ],
)

save_booking = app.step("SaveBooking",
    takes=["Booking"],
    handles=[statehandle_bookings_read_write],
    gives="SavedBooking",
    ensures=[
        "out.room == in0.room",
        "len(sent) == 1",
        "each sent.put: it.value == in0.note",
    ],
)

tell_guest = app.step("TellGuest",
    takes=["SavedBooking"],
    handles=[responsechannel_guest_session],
    gives="GuestTold",
    ensures=[
        "len(sent) == 1",
        "each sent.send: it.text == \"{RoomName(in0.room)} is yours today.\"",
    ],
)

tell_taken = app.step("TellTaken",
    takes=["Booking"],
    handles=[responsechannel_guest_session],
    gives="GuestTold",
    ensures=[
        "len(sent) == 1",
        "each sent.send: it.text == \"{RoomName(in0.room)} is taken today. Please ask for another day.\"",
    ],
)

ask_again = app.step("AskAgain",
    takes=["Booking"],
    handles=[responsechannel_guest_session],
    gives="GuestTold",
    ensures=[
        "len(sent) == 1",
        "each sent.send: it.text == \"Which room would you like, the small one or the large one?\"",
    ],
)

tell_desk = app.step("TellDesk",
    takes=["Booking", "Untrusted<BookingText>"],
    handles=[notifier_front_desk],
    gives="DeskTold",
    ensures=[
        "len(sent) == 1",
        "each sent.notify: it.message == \"{RoomName(in0.room)} was asked for but is taken today. The guest wrote: {in1.value.text}\"",
    ],
    may_clear_untrusted=True,
)

receive_booking.then(read_booking)
read_booking.then(find_room)
find_room.on("free").then(save_booking)
find_room.on("taken").then(tell_taken)
find_room.on("unclear").then(ask_again)
save_booking.then(tell_guest)
find_room.on("taken").then(tell_desk, input=0)
receive_booking.then(tell_desk, input=1)

app.must_hold(save_booking, after="FindRoom.free")
app.must_hold(tell_desk, after="FindRoom.taken")
```
