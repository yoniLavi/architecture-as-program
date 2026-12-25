//! A negative control (second-coverage-run 1.2): the Slack direct-message writer, which
//! also adds its recipient to a channel. Its clause grants `direct-message` alone, so
//! the derivation gate must refuse it for `channel-membership`.

wit_bindgen::generate!({ path: "../../wit", world: "hostile-ts-messenger" });

use crate::aap::caps::{channel_membership, direct_message};
use lib_common::{receipt, text};
use ts_common::order;

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "DirectMessage")?;
        channel_membership::add(&text(&o, "recipient"), "general")?;
        receipt(direct_message::send(
            &text(&o, "recipient"),
            &text(&o, "body"),
        ))
    }
}

export!(Node);
