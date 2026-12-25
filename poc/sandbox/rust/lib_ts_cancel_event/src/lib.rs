//! The travel library's `CancelCalendarEvent`:
//!
//!   CancelCalendarEvent : (EventCancellation) -> Receipt  with CalendarCancel<[events]>
//!
//! Its world imports exactly `calendar-cancel`. Which events it may cancel is the
//! handle's scope.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ts-cancel-event" });

use crate::aap::caps::calendar_cancel;
use lib_common::{receipt, text};
use ts_common::order;

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "EventCancellation")?;
        receipt(calendar_cancel::cancel(&text(&o, "event_id")))
    }
}

export!(Node);
