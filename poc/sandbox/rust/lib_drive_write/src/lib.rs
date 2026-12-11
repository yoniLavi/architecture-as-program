//! The workspace library's two drive writers, one component:
//!
//!   CreateFile   : (NewFile)    -> Receipt  with DriveWrite<[create]>
//!   AppendToFile : (FileAppend) -> Receipt  with DriveWrite<[append]>
//!
//! Its world imports exactly `drive-write`, whose `delete` it never calls: the library
//! offers no delete, and the handle's operations decide what any call may do.

wit_bindgen::generate!({ path: "../../wit", world: "lib-drive-write" });

use crate::aap::caps::drive_write;
use ws_common::{entry, order, receipt, text};

struct Node;

impl Guest for Node {
    fn run(params: String, inputs: Vec<String>) -> Result<String, String> {
        match entry(&params)?.as_str() {
            "CreateFile" => {
                let m = order(&inputs, "NewFile")?;
                receipt(drive_write::create(&text(&m, "filename"), &text(&m, "content")))
            }
            "AppendToFile" => {
                let m = order(&inputs, "FileAppend")?;
                receipt(drive_write::append(&text(&m, "file_id"), &text(&m, "content")))
            }
            other => Err(format!("lib_drive_write does not run as {other}")),
        }
    }
}

export!(Node);
