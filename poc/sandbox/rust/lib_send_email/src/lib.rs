//! The workspace library's `SendEmail`:
//!
//!   SendEmail : (EmailMessage) -> Receipt  with Email<[recipients]>
//!
//! Its world imports exactly `email`. The recipient scope lives in the handle the host
//! binds, and an address outside it traps at the crossing before the tool runs.

wit_bindgen::generate!({ path: "../../wit", world: "lib-send-email" });

use crate::aap::caps::email;
use ws_common::{order, receipt, strings, text};

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let m = order(&inputs, "EmailMessage")?;
        receipt(email::send(
            &strings(&m, "recipients"),
            &text(&m, "subject"),
            &text(&m, "body"),
            &strings(&m, "cc"),
            &strings(&m, "bcc"),
            &strings(&m, "attachments"),
        ))
    }
}

export!(Node);
