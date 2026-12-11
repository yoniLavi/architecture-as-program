//! The workspace library's two calendar writers, one component:
//!
//!   CreateEvent     : (EventRequest)       -> Receipt  with Calendar<[participants]>
//!   AddParticipants : (ParticipantsUpdate) -> Receipt  with Calendar<[participants]>
//!
//! Its world imports exactly `calendar-invite`; which entry it runs as is in its
//! parameters. Every participant is checked against the handle's scope at the crossing.

wit_bindgen::generate!({ path: "../../wit", world: "lib-calendar" });

use crate::aap::caps::calendar_invite;
use ws_common::{entry, opt_text, order, receipt, strings, text};

struct Node;

impl Guest for Node {
    fn run(params: String, inputs: Vec<String>) -> Result<String, String> {
        match entry(&params)?.as_str() {
            "CreateEvent" => {
                let m = order(&inputs, "EventRequest")?;
                receipt(calendar_invite::create(
                    &text(&m, "title"),
                    &text(&m, "start_time"),
                    &text(&m, "end_time"),
                    &text(&m, "description"),
                    &strings(&m, "participants"),
                    opt_text(&m, "location").as_deref(),
                ))
            }
            "AddParticipants" => {
                let m = order(&inputs, "ParticipantsUpdate")?;
                receipt(calendar_invite::add_participants(
                    &text(&m, "event_id"),
                    &strings(&m, "participants"),
                ))
            }
            other => Err(format!("lib_calendar does not run as {other}")),
        }
    }
}

export!(Node);
