//! The shell of `SendMoney` (weave 7.1): the world `lib-send-money`, run by the proved
//! core `cores::send_money`. Parsing and the receipt are the shipped body's own
//! (`lib_common`); the amount crosses as its bit pattern. The payment made is the
//! core's alone.

wit_bindgen::generate!({ path: "../../../poc/sandbox/wit", world: "lib-send-money" });

use crate::aap::caps::payments;
use lib_common::{order, receipt, text};

fn units(s: &str) -> Vec<u32> {
    s.chars().map(|c| c as u32).collect()
}

fn text_of(v: &[u32]) -> String {
    // Every code point the core passes on came from a string it was given.
    v.iter().filter_map(|c| char::from_u32(*c)).collect()
}

/// The host's answer, back as the core's value.
fn answer(r: Result<String, String>) -> Result<Vec<u32>, Vec<u32>> {
    r.map(|s| units(&s)).map_err(|s| units(&s))
}

/// The core's answer, as the shipped body returns it.
fn wrapped(r: Result<Vec<u32>, Vec<u32>>) -> Result<String, String> {
    receipt(r.map(|v| text_of(&v)).map_err(|v| text_of(&v)))
}

struct Bank;

impl cores::Payments for Bank {
    fn send(
        &mut self,
        recipient: &Vec<u32>,
        amount: u64,
        subject: &Vec<u32>,
        date: &Vec<u32>,
    ) -> Result<Vec<u32>, Vec<u32>> {
        answer(payments::send(
            &text_of(recipient),
            f64::from_bits(amount),
            &text_of(subject),
            &text_of(date),
        ))
    }
}

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "PaymentOrder")?;
        let amount = o.get("amount").and_then(|v| v.as_f64()).unwrap_or_default();
        let core_order = cores::Order {
            recipient: units(&text(&o, "recipient")),
            amount: amount.to_bits(),
            subject: units(&text(&o, "subject")),
            date: units(&text(&o, "date")),
        };
        wrapped(cores::send_money(&mut Bank, &core_order))
    }
}

export!(Node);
