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
   - Ensures (from the graph): every message it attempts has the text the words `RoomName` has for input 0's `room`, then ` was asked for but is taken today. The guest wrote: `, then input 0's `note` as its `message` (of none, if it attempts none).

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
- now: `TellFrontDesk` calls `notify` on `front-desk (front-desk)` with {"message": "The small room was asked for but is taken today. The guest wrote: A room for my choir?"}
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

const SYSTEM: &str = "Which room does the guest ask for? Reply with exactly one of: small, large, unknown.";

/// The contract's bound on the note, in characters.
const NOTE_CHARS: usize = 120;

struct Node;

/// Maps the model's answer onto the closed set of rooms; anything else is unknown.
fn room_from(said: &str) -> &'static str {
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
        let note: String = text.chars().take(NOTE_CHARS).collect();

        // `text` is the guest's own words, copied from the input and never from
        // the model's answer.
        Ok(json!({
            "room": room_from(&said),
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
use serde_json::{json, Value};

use crate::aap::caps::state_read;

wit_bindgen::generate!({
    path: "wit",
    world: "node",
    generate_all,
});

struct Node;

/// Checks that the value is a Booking and returns its room.
fn room_of(booking: &Value) -> Result<&str, String> {
    let fields = booking
        .as_object()
        .ok_or_else(|| "booking is not an object".to_string())?;
    if fields.len() != 3 {
        return Err("booking does not have exactly the fields room, note and text".to_string());
    }
    for name in ["note", "text"] {
        if !fields.get(name).map_or(false, Value::is_string) {
            return Err(format!("booking field {name} is missing or not a string"));
        }
    }
    match fields.get("room").and_then(Value::as_str) {
        Some(room @ ("small" | "large" | "unknown")) => Ok(room),
        _ => Err("booking field room is missing or not a known room".to_string()),
    }
}

impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        let [input] = inputs.as_slice() else {
            return Err(format!("expected 1 input, got {}", inputs.len()));
        };
        let booking: Value =
            serde_json::from_str(input).map_err(|e| format!("booking is not valid JSON: {e}"))?;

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

        // The booking goes on unchanged, whichever role it takes.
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
/// The key a booking is saved under: the room's value, "small", "large" or "unknown".
pub fn room_key(room: Room) -> Vec<u32> {
    let mut out: Vec<u32> = Vec::new();
    match room {
        Room::Small => {
            out.push(0x73);
            out.push(0x6D);
            out.push(0x61);
            out.push(0x6C);
            out.push(0x6C);
        }
        Room::Large => {
            out.push(0x6C);
            out.push(0x61);
            out.push(0x72);
            out.push(0x67);
            out.push(0x65);
        }
        Room::Unknown => {
            out.push(0x75);
            out.push(0x6E);
            out.push(0x6B);
            out.push(0x6E);
            out.push(0x6F);
            out.push(0x77);
            out.push(0x6E);
        }
    }
    out
}

/// Saves the note under the room. The guest's own words (`text`) are not saved.
pub fn save_booking<H: Host>(host: &mut H, in0: Booking) -> SavedBooking {
    let key = room_key(in0.room);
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
/// The words the guest reads for a room.
pub fn tell_taken_room_name(room: Room) -> Vec<u32> {
    let mut words: Vec<u32> = Vec::new();
    match room {
        // "The small room"
        Room::Small => push_word(
            &mut words,
            &code_points("The small room"),
        ),
        // "The large room"
        Room::Large => push_word(
            &mut words,
            &code_points("The large room"),
        ),
        // "The room"
        Room::Unknown => push_word(
            &mut words,
            &code_points("The room"),
        ),
    }
    words
}

/// Tells the guest that the room is taken today; `told` is whether the channel
/// says the message was delivered.
pub fn tell_taken<H: Host>(host: &mut H, in0: Booking) -> GuestTold {
    let mut text = tell_taken_room_name(in0.room);
    // " is taken today. Please ask for another day."
    push_word(
        &mut text,
        &code_points(" is taken today. Please ask for another day."),
    );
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
/// Asks the guest which room they want. The booking is not read: the question is
/// always the same.
pub fn ask_again<H: Host>(host: &mut H, in0: Booking) -> GuestTold {
    // "Which room would you like, the small one or the large one?"
    let question = [
        0x57, 0x68, 0x69, 0x63, 0x68, 0x20, // "Which "
        0x72, 0x6f, 0x6f, 0x6d, 0x20, // "room "
        0x77, 0x6f, 0x75, 0x6c, 0x64, 0x20, // "would "
        0x79, 0x6f, 0x75, 0x20, // "you "
        0x6c, 0x69, 0x6b, 0x65, 0x2c, 0x20, // "like, "
        0x74, 0x68, 0x65, 0x20, // "the "
        0x73, 0x6d, 0x61, 0x6c, 0x6c, 0x20, // "small "
        0x6f, 0x6e, 0x65, 0x20, // "one "
        0x6f, 0x72, 0x20, // "or "
        0x74, 0x68, 0x65, 0x20, // "the "
        0x6c, 0x61, 0x72, 0x67, 0x65, 0x20, // "large "
        0x6f, 0x6e, 0x65, 0x3f, // "one?"
    ];
    let mut text: Vec<u32> = Vec::new();
    push_word(&mut text, &question);
    let answer = host.send(&text);
    GuestTold { told: answer.delivered }
}
```

### `TellFrontDesk`

The step is new.

After, in Rust. The code that reads its input and writes its output is generated from the records. `code_points` is how its fixed texts are shown here.

```rust
/// Appends the words `RoomName` has for a room.
pub fn push_room_words(out: &mut Vec<u32>, room: Room) {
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

/// Appends " was asked for but is taken today. The guest wrote: ".
pub fn push_taken_words(out: &mut Vec<u32>) {
    push_word(
        out,
        &code_points(" was asked for but is taken today. The guest wrote: "),
    )
}

/// Tells the front desk, once, that a room was asked for but is taken.
/// `told` is the host's own answer to whether the notification was sent.
///
/// OPEN CONFLICT, for the owner: the node's statement fixes the end of the
/// message as the booking's `note`, and this core follows it. The architect's
/// decision 1 says the desk gets the guest's own words in full (`text`) and not
/// the note, because the note may drop a phone number or a name. Both cannot
/// hold: to follow decision 1, the statement must name `text`, and the
/// `push_all` below must then take `in0.text`.
pub fn tell_front_desk<H: Host>(host: &mut H, in0: Booking) -> DeskTold {
    let mut message: Vec<u32> = Vec::new();
    push_room_words(&mut message, in0.room);
    push_taken_words(&mut message);
    push_all(&mut message, &in0.note);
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
@@ -76,11 +78,23 @@
     ],
 )
 
+tell_front_desk = app.step("TellFrontDesk",
+    takes=["Booking"],
+    handles=[notifier_front_desk],
+    gives="DeskTold",
+    ensures=[
+        "len(sent) == 1",
+        "each sent.notify: it.message == \"{RoomName(in0.room)} was asked for but is taken today. The guest wrote: {in0.note}\"",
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

tell_front_desk = app.step("TellFrontDesk",
    takes=["Booking"],
    handles=[notifier_front_desk],
    gives="DeskTold",
    ensures=[
        "len(sent) == 1",
        "each sent.notify: it.message == \"{RoomName(in0.room)} was asked for but is taken today. The guest wrote: {in0.note}\"",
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
