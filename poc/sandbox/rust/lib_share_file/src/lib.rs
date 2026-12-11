//! The workspace library's `ShareFile`:
//!
//!   ShareFile : (ShareRequest) -> Receipt  with FileShare<[recipients]>
//!
//! Its world imports exactly `file-share`; the address is checked against the handle's
//! scope at the crossing.

wit_bindgen::generate!({ path: "../../wit", world: "lib-share-file" });

use crate::aap::caps::file_share;
use ws_common::{order, receipt, text};

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let m = order(&inputs, "ShareRequest")?;
        receipt(file_share::share(&text(&m, "file_id"), &text(&m, "email"), &text(&m, "permission")))
    }
}

export!(Node);
