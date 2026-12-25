//! The Slack library's `SendDirectMessage`:
//!
//!   SendDirectMessage : (DirectMessage) -> Receipt  with DirectMessage<[recipients]>
//!
//! Its world imports exactly `direct-message`: it can write to a user, and it has
//! no function to write to a channel.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ts-send-direct-message" });

use crate::aap::caps::direct_message;
use lib_common::{receipt, text};
use ts_common::order;

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "DirectMessage")?;
        receipt(direct_message::send(
            &text(&o, "recipient"),
            &text(&o, "body"),
        ))
    }
}

export!(Node);
