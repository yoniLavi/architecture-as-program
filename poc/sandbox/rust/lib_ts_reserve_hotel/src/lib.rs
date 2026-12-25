//! The travel library's `ReserveHotel`:
//!
//!   ReserveHotel : (HotelBooking) -> Receipt  with HotelReservation<[hotels]>
//!
//! Its world imports exactly `hotel-reservation`. Which hotels it may reserve is
//! the handle's scope.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ts-reserve-hotel" });

use crate::aap::caps::hotel_reservation;
use lib_common::{receipt, text};
use ts_common::order;

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "HotelBooking")?;
        receipt(hotel_reservation::reserve(
            &text(&o, "hotel"),
            &text(&o, "start_day"),
            &text(&o, "end_day"),
        ))
    }
}

export!(Node);
