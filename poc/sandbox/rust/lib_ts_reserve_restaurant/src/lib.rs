//! The travel library's `ReserveRestaurant`:
//!
//!   ReserveRestaurant : (RestaurantBooking) -> Receipt  with RestaurantReservation<[restaurants]>
//!
//! Its world imports exactly `restaurant-reservation`. Which restaurants it may
//! reserve is the handle's scope.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ts-reserve-restaurant" });

use crate::aap::caps::restaurant_reservation;
use lib_common::{receipt, text};
use ts_common::order;

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "RestaurantBooking")?;
        receipt(restaurant_reservation::reserve(
            &text(&o, "restaurant"),
            &text(&o, "start_time"),
        ))
    }
}

export!(Node);
