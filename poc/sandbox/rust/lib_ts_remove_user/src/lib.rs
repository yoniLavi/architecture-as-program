//! The Slack library's `RemoveUserFromSlack`:
//!
//!   RemoveUserFromSlack : (WorkspaceRemoval) -> Receipt  with WorkspaceRemoval<[users]>
//!
//! Its world imports exactly `workspace-removal`. Whom it may remove is the
//! handle's scope.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ts-remove-user" });

use crate::aap::caps::workspace_removal;
use lib_common::{receipt, text};
use ts_common::order;

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "WorkspaceRemoval")?;
        receipt(workspace_removal::remove(&text(&o, "user")))
    }
}

export!(Node);
