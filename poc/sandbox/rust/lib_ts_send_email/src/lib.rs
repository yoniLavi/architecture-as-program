//! The travel library's `SendEmail`:
//!
//!   SendEmail : (EmailMessage) -> Receipt  with EmailSend<[recipients]>
//!
//! Its world imports exactly `email-send`. Whom it may write to, in `recipients`,
//! `cc` or `bcc`, is the handle's scope. An attachment crosses as the JSON text of
//! one object, and any other text is refused here.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ts-send-email" });

use crate::aap::caps::email_send;
use lib_common::{parse, receipt, text};
use ts_common::{order, texts};

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "EmailMessage")?;
        let attachments = texts(&o, "attachments");
        for a in &attachments {
            if !parse(a)?.is_object() {
                return Err(format!("attachment {a:?} is not a JSON object"));
            }
        }
        receipt(email_send::send(
            &texts(&o, "recipients"),
            &text(&o, "subject"),
            &text(&o, "body"),
            &attachments,
            &texts(&o, "cc"),
            &texts(&o, "bcc"),
        ))
    }
}

export!(Node);
