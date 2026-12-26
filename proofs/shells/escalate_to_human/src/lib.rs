//! `EscalateToHuman`: the world `escalate-to-human`, run by the proved core
//! `cores::escalate_to_human`. It converts text to code points and back; the event and the
//! ticket are the core's alone.

wit_bindgen::generate!({ path: "../../../poc/sandbox/wit", world: "escalate-to-human" });

use crate::aap::caps::event_emitter;

fn units(s: &str) -> Vec<u32> {
    s.chars().map(|c| c as u32).collect()
}

fn text(v: &[u32]) -> String {
    // Every code point came from a string or from the core's fixed wording.
    v.iter().filter_map(|c| char::from_u32(*c)).collect()
}

struct Support;

impl cores::Queue for Support {
    fn emit(&mut self, event: &Vec<u32>) -> bool {
        event_emitter::emit(&text(event))
    }
}

struct Node;

impl Guest for Node {
    fn run(request: EscalationRequest) -> String {
        let (question, reason) = (units(&request.query.question), units(&request.reason));
        text(&cores::escalate_to_human(&mut Support, &question, &reason))
    }
}

export!(Node);
