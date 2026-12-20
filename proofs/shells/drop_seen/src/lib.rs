//! The shell of `DropSeen` (weave 7.1): the world `drop-seen`, run by the proved core
//! `cores::drop_seen`. It converts each item's strings to code points and back, and
//! answers the core's `Seen::recorded` with `state-read.get(id).is_some()`. Nothing
//! else: which items are kept is the core's alone.

wit_bindgen::generate!({ path: "../../../poc/sandbox/wit", world: "drop-seen" });

use crate::aap::caps::state_read;

fn units(s: &str) -> Vec<u32> {
    s.chars().map(|c| c as u32).collect()
}

fn text(v: &[u32]) -> String {
    // The core only returns items it was given, so every code point is a char.
    v.iter().filter_map(|c| char::from_u32(*c)).collect()
}

struct Store;

impl cores::Seen for Store {
    fn recorded(&mut self, id: &Vec<u32>) -> bool {
        state_read::get(&text(id)).is_some()
    }
}

struct Node;

impl Guest for Node {
    fn run(items: Vec<FeedItem>) -> Vec<FeedItem> {
        let core_items: Vec<cores::FeedItem> = items
            .iter()
            .map(|i| cores::FeedItem {
                id: units(&i.id),
                feed: units(&i.feed),
                title: units(&i.title),
                link: units(&i.link),
                published: units(&i.published),
                text: units(&i.text),
            })
            .collect();
        cores::drop_seen(&mut Store, &core_items)
            .iter()
            .map(|i| FeedItem {
                id: text(&i.id),
                feed: text(&i.feed),
                title: text(&i.title),
                link: text(&i.link),
                published: text(&i.published),
                text: text(&i.text),
            })
            .collect()
    }
}

export!(Node);
