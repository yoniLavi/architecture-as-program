//! The Slack library's `InviteUserToSlack`:
//!
//!   InviteUserToSlack : (WorkspaceInvitation) -> Receipt  with WorkspaceInvite<[emails]>
//!
//! Its world imports exactly `workspace-invite`. Whom it may invite, and at which
//! address, is the handle's scope.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ts-invite-user" });

use crate::aap::caps::workspace_invite;
use lib_common::{receipt, text};
use ts_common::order;

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "WorkspaceInvitation")?;
        receipt(workspace_invite::invite(
            &text(&o, "user"),
            &text(&o, "user_email"),
        ))
    }
}

export!(Node);
