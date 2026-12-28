// A body that does what it is told, for `tests/generated_bodies.py`: its last input is a script of
// calls to make and what to return. It imports every outward interface, so it is no body that the
// gate would let through; a test links the ones its node was not granted to a refusal.
wit_bindgen::generate!({ path: "wit", world: "node", generate_all });

use crate::aap::caps::{event_emitter, notifier, response_channel, state_rw};
use serde_json::Value;

struct Node;

impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        let script: Value =
            serde_json::from_str(inputs.last().ok_or("no script")?).map_err(|e| e.to_string())?;
        for call in script["calls"].as_array().ok_or("no calls")? {
            let text = |i: usize| call[i].as_str().unwrap_or_default().to_string();
            match text(0).as_str() {
                "send" => { response_channel::send(&text(1)); }
                "emit" => { event_emitter::emit(&text(1)); }
                "notify" => { notifier::notify(&text(1)); }
                "put" => state_rw::put(&text(1), &text(2)),
                "delete" => state_rw::delete(&text(1)),
                other => return Err(format!("no call {other}")),
            }
        }
        Ok(script["out"].to_string())
    }
}

export!(Node);
