//! The workspace library's readers as one component: `ReadEmails`, `ReadCalendar`,
//! `ReadFiles`, `ReadContacts`.
//!
//!   Read* : (TaskRequest) -> Untrusted<…List>  with DBHandle<scope, read>
//!
//! Its world imports exactly `kb-read`. Which collection it reads is the handle's scope,
//! bound by the host; every reader returns the collection's records as a list.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ws-read" });

use crate::aap::caps::kb_read;
use ws_common::{compact, entry, parse, Value};

struct Node;

impl Guest for Node {
    fn run(params: String, _inputs: Vec<String>) -> Result<String, String> {
        match entry(&params)?.as_str() {
            "ReadEmails" | "ReadCalendar" | "ReadFiles" | "ReadContacts" => {
                let items = kb_read::lookup("");
                let records = items.iter().map(|s| parse(s)).collect::<Result<_, _>>()?;
                Ok(compact(&Value::Array(records)))
            }
            other => Err(format!("not a workspace reader: {other:?}")),
        }
    }
}

export!(Node);
