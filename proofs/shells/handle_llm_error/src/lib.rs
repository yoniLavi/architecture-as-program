//! `HandleLLMError`: the world `handle-llm-error`, run by the proved core
//! `cores::handle_llm_error`. It converts text to code points and back; the message sent is
//! the core's alone.

wit_bindgen::generate!({ path: "../../../poc/sandbox/wit", world: "handle-llm-error" });

use crate::aap::caps::response_channel;

fn units(s: &str) -> Vec<u32> {
    s.chars().map(|c| c as u32).collect()
}

fn text(v: &[u32]) -> String {
    // Every code point came from a string or from the core's fixed wording.
    v.iter().filter_map(|c| char::from_u32(*c)).collect()
}

struct Customer;

impl cores::Channel for Customer {
    fn send(&mut self, message: &Vec<u32>) -> cores::Confirmation {
        let c = response_channel::send(&text(message));
        cores::Confirmation { session: units(&c.session), delivered: c.delivered }
    }
}

struct Node;

impl Guest for Node {
    fn run(error: LlmError) -> DeliveryConfirmation {
        let c = cores::handle_llm_error(&mut Customer, &units(&error.message));
        DeliveryConfirmation { session: text(&c.session), delivered: c.delivered }
    }
}

export!(Node);
