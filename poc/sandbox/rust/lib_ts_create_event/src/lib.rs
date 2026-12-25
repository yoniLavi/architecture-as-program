//! The travel library's `CreateCalendarEvent`:
//!
//!   CreateCalendarEvent : (CalendarEvent) -> Receipt  with CalendarCreate<[participants]>
//!
//! Its world imports exactly `calendar-create`: it can add an event, and it has no
//! function to cancel one. Whom it may invite is the handle's scope.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ts-create-event" });

use crate::aap::caps::calendar_create;
use lib_common::{opt_text, receipt, text};
use ts_common::{order, texts};

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "CalendarEvent")?;
        receipt(calendar_create::create(
            &text(&o, "title"),
            &text(&o, "start_time"),
            &text(&o, "end_time"),
            opt_text(&o, "description").as_deref(),
            &texts(&o, "participants"),
            opt_text(&o, "location").as_deref(),
        ))
    }
}

export!(Node);
