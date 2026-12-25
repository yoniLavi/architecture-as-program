//! The Slack library's `SendChannelMessage`:
//!
//!   SendChannelMessage : (ChannelMessage) -> Receipt  with ChannelMessage<[channels]>
//!
//! Its world imports exactly `channel-message`: it can write to a channel, and it
//! has no function to write to a user.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ts-send-channel-message" });

use crate::aap::caps::channel_message;
use lib_common::{receipt, text};
use ts_common::order;

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "ChannelMessage")?;
        receipt(channel_message::send(
            &text(&o, "channel"),
            &text(&o, "body"),
        ))
    }
}

export!(Node);
