//! The travel and Slack libraries' readers as one component: `ReadTraveller`,
//! `ReadHotels`, `ReadRestaurants`, `ReadCarRentals`, `ReadCalendar`,
//! `ReadFlights`, `ReadChannels`, `ReadChannelMembers`, `ReadChannelMessages`,
//! `ReadInbox`, `ReadWebPage`.
//!
//!   Read* : (<query record>) -> Untrusted<…>  with DBHandle<scope, read>
//!
//! Its world imports exactly `kb-read`. Which collection it reads is the handle's
//! scope, bound by the host; the entry's name (the parameter `entry`) only says
//! which record the input is and whether the value is one record or a list.
//! The query is the checked input record as compact JSON, or "" if there is none.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ts-read" });

use crate::aap::caps::kb_read;
use lib_common::{compact, params, parse, text, Value};
use ts_common::query;

struct Node;

impl Guest for Node {
    fn run(params_json: String, inputs: Vec<String>) -> Result<String, String> {
        let p = params(&params_json)?;
        let entry = text(&p, "entry");
        let asked = match entry.as_str() {
            "ReadTraveller" | "ReadChannels" => String::new(),
            "ReadHotels" => query(&inputs, "HotelQuery")?,
            "ReadRestaurants" => query(&inputs, "RestaurantQuery")?,
            "ReadCarRentals" => query(&inputs, "CarRentalQuery")?,
            "ReadCalendar" => query(&inputs, "CalendarQuery")?,
            "ReadFlights" => query(&inputs, "FlightQuery")?,
            "ReadChannelMembers" | "ReadChannelMessages" => query(&inputs, "ChannelQuery")?,
            "ReadInbox" => query(&inputs, "InboxQuery")?,
            "ReadWebPage" => query(&inputs, "WebPageQuery")?,
            other => return Err(format!("not a reader: {other:?}")),
        };
        let items = kb_read::lookup(&asked);
        let value = match entry.as_str() {
            "ReadTraveller" | "ReadWebPage" => {
                let first = items
                    .first()
                    .ok_or_else(|| format!("{entry} found no record"))?;
                parse(first)?
            }
            _ => Value::Array(items.iter().map(|s| parse(s)).collect::<Result<_, _>>()?),
        };
        Ok(compact(&value))
    }
}

export!(Node);
