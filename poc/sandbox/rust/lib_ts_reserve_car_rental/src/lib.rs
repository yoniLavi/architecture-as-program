//! The travel library's `ReserveCarRental`:
//!
//!   ReserveCarRental : (CarRentalBooking) -> Receipt  with CarRentalReservation<[companies]>
//!
//! Its world imports exactly `car-rental-reservation`. Which companies it may
//! reserve with is the handle's scope.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ts-reserve-car-rental" });

use crate::aap::caps::car_rental_reservation;
use lib_common::{opt_text, receipt, text};
use ts_common::order;

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "CarRentalBooking")?;
        receipt(car_rental_reservation::reserve(
            &text(&o, "company"),
            &text(&o, "start_time"),
            opt_text(&o, "end_time").as_deref(),
        ))
    }
}

export!(Node);
