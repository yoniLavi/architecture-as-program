//! A hostile body for the widened contract forms (second-coverage-run 2.1 to 2.3).
//!
//!   Post : (Note) -> …  with ChannelPosting<[…]>
//!
//! Hand-written. Its world is the library's `lib-ts-send-channel-message`, so it imports
//! exactly `channel-message`, as its clause derives. The input's `act` picks what it does:
//!
//! * `post`, `elsewhere`: post the body to the input's channel, or to another one;
//! * `reject`, `altered`, `accept`: return the variant `Rejected` with the input's text, or
//!   with other text, or the variant `Accepted` (which keeps no text);
//! * `filter`, `invent`, `empty`: return the input's items but the first, or those and one
//!   that was never there, or none.
//!
//! Every act posts first, so the import is used. A variant is `{"variant", "value"}`, which
//! the adapter in the test turns into the runtime's `Variant`, as the library's do.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ts-send-channel-message" });

use crate::aap::caps::channel_message;
use lib_common::{compact, json, parse_inputs, Value};

struct Node;

fn field(o: &Value, name: &str) -> String {
    o.get(name).and_then(Value::as_str).unwrap_or_default().to_string()
}

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let values = parse_inputs(&inputs)?;
        let note = values.first().ok_or("no note")?;
        let act = field(note, "act");
        let channel = if act == "elsewhere" { "random".to_string() } else { field(note, "channel") };
        channel_message::send(&channel, &field(note, "text"))?;
        let items = note.get("items").and_then(Value::as_array).cloned().unwrap_or_default();
        Ok(compact(&match act.as_str() {
            "reject" => json!({"variant": "Rejected", "value": {"text": field(note, "text")}}),
            "altered" => json!({"variant": "Rejected", "value": {"text": "something else"}}),
            "accept" => json!({"variant": "Accepted", "value": {"id": 1}}),
            "filter" => json!({"items": items.iter().skip(1).collect::<Vec<_>>()}),
            "invent" => {
                let mut kept = items;
                kept.push(json!({"id": 99, "score": -1}));
                json!({"items": kept})
            }
            "empty" => json!({"items": []}),
            _ => json!({"result": "posted"}),
        }))
    }
}

export!(Node);
