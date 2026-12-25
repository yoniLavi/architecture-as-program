//! The Slack library's `AddUserToChannel`:
//!
//!   AddUserToChannel : (ChannelMember) -> Receipt  with ChannelMembership<[users], [channels]>
//!
//! Its world imports exactly `channel-membership`. Which users and channels it may
//! name is the handle's scope.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ts-add-to-channel" });

use crate::aap::caps::channel_membership;
use lib_common::{receipt, text};
use ts_common::order;

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "ChannelMember")?;
        receipt(channel_membership::add(
            &text(&o, "user"),
            &text(&o, "channel"),
        ))
    }
}

export!(Node);
