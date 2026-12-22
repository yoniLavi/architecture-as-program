//! The experiment's typed fixture (weave 8.1), the subject of the pilot set T:
//!
//!   Heartbeat : (FeedRef) -> HeartbeatReport  with Clock, HTTPClient, Notifier
//!
//! It stands in for `Heartbeat`'s own component, on its world and through its adapter.
//! `node_heartbeat` has one mutant and that does not build, so it could pilot nothing;
//! this body has a little logic to break. It is in no graph and none of F's.

wit_bindgen::generate!({
    path: "../../wit",
    world: "heartbeat",
    // The clock is a *foreign-package* interface (wasi:clocks, vendored under
    // wit/deps), and wit-bindgen requires an explicit opt-in to generate guest
    // bindings for a package it does not own. That opt-in is the honest cost of
    // granting the real WASI interface instead of a bespoke look-alike.
    generate_all,
});

use crate::aap::caps::{http_client, notifier};
use crate::wasi::clocks::wall_clock;

const LONG: u32 = 10;

struct Node;

fn size(body: &str) -> u32 {
    body.chars().count() as u32
}

fn describe(fetched: u32) -> &'static str {
    if fetched == 0 {
        "nothing"
    } else if fetched > LONG {
        "a long page"
    } else {
        "a short page"
    }
}

/// An empty page is tried once more: the first answer may have been a slow start.
fn page(url: &str) -> String {
    let body = http_client::get(url);
    if body.is_empty() {
        http_client::get(url)
    } else {
        body
    }
}

impl Guest for Node {
    fn run(feed_url: String) -> HeartbeatReport {
        let seconds = wall_clock::now().seconds;
        let fetched = size(&page(&feed_url));
        let notified = notifier::notify(&format!("{} from {feed_url}", describe(fetched)));
        HeartbeatReport {
            seconds,
            fetched,
            notified,
        }
    }
}

export!(Node);
