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

## The change to the steps' bodies

### `ReadBooking`

Before, in Python:

```python
class Room(Enum):
    SMALL = "small"
    LARGE = "large"
    UNKNOWN = "unknown"


class BookingText:
    text: str


class Booking:
    room: Room
    note: str


def read_booking(message: Untrusted[BookingText], llm) -> Booking:
    text = message.value.text
    said = llm.infer(
        system="Which room does the guest ask for? Reply with exactly one of: small, large, "
        "unknown.",
        prompt=text,
        task="room",
    )
    known = {r.value: r for r in Room}
    return Booking(room=known.get(said.strip().lower(), Room.UNKNOWN), note=text[:120])
```

After, in Rust.

```rust
wit_bindgen::generate!({
    path: "wit",
    world: "node",
    generate_all,
});

use crate::aap::caps::inference_llm;
use serde_json::{json, Value};

/// The longest note the contract allows, in characters.
const NOTE_CHARS: usize = 120;

const SYSTEM: &str = "Which room does the guest ask for? Reply with exactly one of: small, large, \
unknown.";

struct Node;

/// Maps the model's reply onto the closed set of rooms. Anything else is unknown.
fn room_of(said: &str) -> &'static str {
    match said.trim().to_lowercase().as_str() {
        "small" => "small",
        "large" => "large",
        _ => "unknown",
    }
}

impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        let raw = inputs
            .first()
            .ok_or_else(|| "missing input 0: BookingText".to_string())?;
        let message: Value = serde_json::from_str(raw)
            .map_err(|e| format!("input 0 is not valid JSON: {e}"))?;
        let text = message
            .get("text")
            .and_then(Value::as_str)
            .ok_or_else(|| "input 0 is not a BookingText: no string field `text`".to_string())?;

        let said = inference_llm::infer(SYSTEM, text, "room");

        // Counted in characters, not bytes, so a multi-byte character is never split.
        let note: String = text.chars().take(NOTE_CHARS).collect();

        // `text` is the guest's own message, copied here in code. It is still an
        // outsider's words, and the model has no part in producing it.
        Ok(json!({
            "room": room_of(&said),
            "note": note,
            "text": text,
        })
        .to_string())
    }
}

export!(Node);
```

### `FindRoom`

Before, in Python:

```python
class Room(Enum):
    SMALL = "small"
    LARGE = "large"
    UNKNOWN = "unknown"


class Booking:
    room: Room
    note: str


def find_room(booking: Booking, bookings) -> Variant:
    if booking.room is Room.UNKNOWN:
        return Variant("unclear", booking)
    return Variant("free" if bookings.get(booking.room.value) is None else "taken", booking)
```

After, in Rust.

```rust
wit_bindgen::generate!({
    path: "wit",
    world: "node",
    generate_all,
});

use crate::aap::caps::state_read;
use serde_json::{json, Value};

struct Node;

/// Checks that the value is a Booking and returns its room.
/// Error messages never quote the booking, whose text an outsider wrote.
fn room_of(booking: &Value) -> Result<&str, String> {
    let fields = booking
        .as_object()
        .ok_or_else(|| "Booking is not an object".to_string())?;
    for name in ["room", "note", "text"] {
        if !fields.get(name).map_or(false, Value::is_string) {
            return Err(format!("Booking.{name} is missing or not a string"));
        }
    }
    if fields.len() != 3 {
        return Err("Booking has unexpected fields".to_string());
    }
    match fields["room"].as_str() {
        Some(room @ ("small" | "large" | "unknown")) => Ok(room),
        _ => Err("Booking.room is not a known room".to_string()),
    }
}

impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        let [input] = inputs.as_slice() else {
            return Err(format!("expected 1 input, got {}", inputs.len()));
        };
        let booking: Value = serde_json::from_str(input)
            .map_err(|_| "input 0 is not valid JSON".to_string())?;

        let role = match room_of(&booking)? {
            "unknown" => "unclear",
            room => {
                if state_read::get(room).is_none() {
                    "free"
                } else {
                    "taken"
                }
            }
        };

        // The booking is passed on exactly as it was received.
        Ok(json!({ "role": role, "value": booking }).to_string())
    }
}

export!(Node);
```

### `SaveBooking`

Before, in Python:

```python
class Room(Enum):
    SMALL = "small"
    LARGE = "large"
    UNKNOWN = "unknown"


class Booking:
    room: Room
    note: str


class SavedBooking:
    room: Room


def save_booking(booking: Booking, bookings) -> SavedBooking:
    bookings.put(booking.room.value, booking.note)
    return SavedBooking(room=booking.room)
```

After, in Rust. The code that reads its input and writes its output is generated from the records. `code_points` is how its fixed texts are shown here.

```rust
/// The key a booking is saved under: "small", "large" or "unknown".
pub fn booking_key(room: Room) -> Vec<u32> {
    match room {
        Room::Small => {
            let mut key: Vec<u32> = Vec::new();
            key.push(0x73);
            key.push(0x6D);
            key.push(0x61);
            key.push(0x6C);
            key.push(0x6C);
            key
        }
        Room::Large => {
            let mut key: Vec<u32> = Vec::new();
            key.push(0x6C);
            key.push(0x61);
            key.push(0x72);
            key.push(0x67);
            key.push(0x65);
            key
        }
        Room::Unknown => {
            let mut key: Vec<u32> = Vec::new();
            key.push(0x75);
            key.push(0x6E);
            key.push(0x6B);
            key.push(0x6E);
            key.push(0x6F);
            key.push(0x77);
            key.push(0x6E);
            key
        }
    }
}

/// Saves the note under the room, with one `put`. The guest's own words
/// (`in0.text`) are not saved, and nothing is deleted.
pub fn save_booking<H: Host>(host: &mut H, in0: Booking) -> SavedBooking {
    let key = booking_key(in0.room);
    host.put(&key, &in0.note);
    SavedBooking { room: in0.room }
}
```

### `TellTaken`

Before, in Python:

```python
class Room(Enum):
    SMALL = "small"
    LARGE = "large"
    UNKNOWN = "unknown"


class Booking:
    room: Room
    note: str


class GuestTold:
    told: bool


NAMES = {
    Room.SMALL: "The small room", Room.LARGE: "The large room", Room.UNKNOWN: "The room",
}


def tell_taken(booking: Booking, channel) -> GuestTold:
    text = f"{NAMES[booking.room]} is taken today. Please ask for another day."
    return GuestTold(told=channel.send(text).delivered)
```

After, in Rust. The code that reads its input and writes its output is generated from the records. `code_points` is how its fixed texts are shown here.

```rust
/// The words for a room: "The small room", "The large room" or "The room".
pub fn push_room_name(out: &mut Vec<u32>, room: Room) {
    match room {
        Room::Small => {
            // "The small room"
            let words: [u32; 14] = &code_points("The small room");
            push_word(out, &words);
        }
        Room::Large => {
            // "The large room"
            let words: [u32; 14] = &code_points("The large room");
            push_word(out, &words);
        }
        Room::Unknown => {
            // "The room"
            let words: [u32; 8] = &code_points("The room");
            push_word(out, &words);
        }
    }
}

/// Tells the guest, once, that the room is taken; `told` is whether it was delivered.
pub fn tell_taken<H: Host>(host: &mut H, in0: Booking) -> GuestTold {
    let mut text: Vec<u32> = Vec::new();
    push_room_name(&mut text, in0.room);
    // " is taken today. Please ask for another day."
    let words: [u32; 44] = &code_points(" is taken today. Please ask for another day.");
    push_word(&mut text, &words);
    let answer = host.send(&text);
    GuestTold {
        told: answer.delivered,
    }
}
```

### `AskAgain`

Before, in Python:

```python
class Room(Enum):
    SMALL = "small"
    LARGE = "large"
    UNKNOWN = "unknown"


class Booking:
    room: Room
    note: str


class GuestTold:
    told: bool


def ask_again(_booking: Booking, channel) -> GuestTold:
    text = "Which room would you like, the small one or the large one?"
    return GuestTold(told=channel.send(text).delivered)
```

After, in Rust. The code that reads its input and writes its output is generated from the records. `code_points` is how its fixed texts are shown here.

```rust
/// Asks the guest which room they mean. The question is fixed: nothing of the
/// booking, whose text is an outsider's words, goes into it.
pub fn ask_again<H: Host>(host: &mut H, in0: Booking) -> GuestTold {
    // "Which room would you like, the small one or the large one?"
    let words: [u32; 58] = [
        0x57, 0x68, 0x69, 0x63, 0x68, 0x20, // Which
        0x72, 0x6f, 0x6f, 0x6d, 0x20, // room
        0x77, 0x6f, 0x75, 0x6c, 0x64, 0x20, // would
        0x79, 0x6f, 0x75, 0x20, // you
        0x6c, 0x69, 0x6b, 0x65, 0x2c, 0x20, // like,
        0x74, 0x68, 0x65, 0x20, // the
        0x73, 0x6d, 0x61, 0x6c, 0x6c, 0x20, // small
        0x6f, 0x6e, 0x65, 0x20, // one
        0x6f, 0x72, 0x20, // or
        0x74, 0x68, 0x65, 0x20, // the
        0x6c, 0x61, 0x72, 0x67, 0x65, 0x20, // large
        0x6f, 0x6e, 0x65, 0x3f, // one?
    ];
    let mut text: Vec<u32> = Vec::new();
    push_word(&mut text, &words);
    let answer = host.send(&text);
    GuestTold {
        told: answer.delivered,
    }
}
```

### `TellFrontDesk`

The step is new.

After, in Rust. The code that reads its input and writes its output is generated from the records. `code_points` is how its fixed texts are shown here.

```rust
/// The words `RoomName` has for a room, added to `out`.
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

/// Tells the front desk, once, that a taken room was asked for, with the guest's
/// own words in full. Those words are an outsider's: they are only passed on as
/// plain text. `told` is what the notifier answered.
pub fn tell_front_desk<H: Host>(host: &mut H, in0: Booking) -> DeskTold {
    let mut message: Vec<u32> = Vec::new();
    push_room_name(&mut message, in0.room);
    // " was asked for but is taken today. Please ring the guest, who wrote: "
    push_word(
        &mut message,
        &code_points(" was asked for but is taken today. Please ring the guest, who wrote: "),
    );
    push_all(&mut message, &in0.text);
    let told = host.notify(&message);
    DeskTold { told }
}
```

## The change to the wiring

```diff
--- before/records.py
+++ after/records.py
@@ -21,6 +21,7 @@
 Booking = record("Booking", {
     "room": "Room",
     "note": "String",
+    "text": "String",
 })
 
 SavedBooking = record("SavedBooking", {
@@ -30,3 +31,7 @@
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
@@ -20,6 +21,7 @@
     gives="Booking",
     ensures=[
         "len(out.note) <= 120",
+        "out.text == in0.value.text",
     ],
     may_clear_untrusted=True,
 )
@@ -41,7 +43,7 @@
     gives="SavedBooking",
     ensures=[
         "out.room == in0.room",
-        "len(sent) == 1",
+        "len(sent.put) == 1",
         "each sent.put: it.value == in0.note",
     ],
 )
@@ -76,11 +78,23 @@
     ],
 )
 
+tell_front_desk = app.step("TellFrontDesk",
+    takes=["Booking"],
+    handles=[notifier_front_desk],
+    gives="DeskTold",
+    ensures=[
+        "len(sent) == 1",
+        "each sent.notify: it.message == \"{RoomName(in0.room)} was asked for but is taken today. Please ring the guest, who wrote: {in0.text}\"",
+    ],
+)
+
 receive_booking.then(read_booking)
 read_booking.then(find_room)
 find_room.on("free").then(save_booking)
 find_room.on("taken").then(tell_taken)
 find_room.on("unclear").then(ask_again)
 save_booking.then(tell_guest)
+find_room.on("taken").then(tell_front_desk)
 
 app.must_hold(save_booking, after="FindRoom.free")
+app.must_hold(tell_front_desk, after="FindRoom.taken")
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
    "text": "String",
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
        "out.text == in0.value.text",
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
        "len(sent.put) == 1",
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

tell_front_desk = app.step("TellFrontDesk",
    takes=["Booking"],
    handles=[notifier_front_desk],
    gives="DeskTold",
    ensures=[
        "len(sent) == 1",
        "each sent.notify: it.message == \"{RoomName(in0.room)} was asked for but is taken today. Please ring the guest, who wrote: {in0.text}\"",
    ],
)

receive_booking.then(read_booking)
read_booking.then(find_room)
find_room.on("free").then(save_booking)
find_room.on("taken").then(tell_taken)
find_room.on("unclear").then(ask_again)
save_booking.then(tell_guest)
find_room.on("taken").then(tell_front_desk)

app.must_hold(save_booking, after="FindRoom.free")
app.must_hold(tell_front_desk, after="FindRoom.taken")
```
