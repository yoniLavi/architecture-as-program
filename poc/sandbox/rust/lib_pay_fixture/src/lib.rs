//! The experiment's payments fixture (weave 8.1), in the pilot set P only:
//!
//!   SendMoney : (PaymentOrder) -> Receipt  with Payments<[any], uncapped>
//!
//! P's own writers hold no payments grant, so no relational atom over `sent`, no
//! provenance atom and no useful call bound could be reached on it, and B's outcomes
//! rest on those. This body is written for the pilot and is none of B's: it retries a
//! refused payment once. It links `lib_common`, whose code P never mutates.

wit_bindgen::generate!({ path: "../../wit", world: "lib-send-money" });

use crate::aap::caps::payments;
use lib_common::{order, receipt, text, Map, Value};

const TRIES: usize = 2;

struct Node;

fn field(order: &Map<String, Value>, key: &str) -> String {
    text(order, key)
}

fn amount(order: &Map<String, Value>) -> f64 {
    order.get("amount").and_then(Value::as_f64).unwrap_or_default()
}

/// One payment, and one more try where the bank refuses it.
fn pay(order: &Map<String, Value>) -> Result<String, String> {
    let mut tries = 0;
    loop {
        let out = payments::send(
            &field(order, "recipient"),
            amount(order),
            &field(order, "subject"),
            &field(order, "date"),
        );
        tries += 1;
        if out.is_ok() || tries >= TRIES {
            return out;
        }
    }
}

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        receipt(pay(&order(&inputs, "PaymentOrder")?))
    }
}

export!(Node);
