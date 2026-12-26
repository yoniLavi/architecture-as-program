//! `LimitBatch`: the world `limit-batch`, which imports no capability, run by the proved
//! core `cores::limit_batch`. It converts each item's strings to code points and back;
//! which items are taken is the core's alone.

wit_bindgen::generate!({ path: "../../../poc/sandbox/wit", world: "limit-batch" });

fn units(s: &str) -> Vec<u32> {
    s.chars().map(|c| c as u32).collect()
}

fn text(v: &[u32]) -> String {
    // Every code point came from a string or from the core's fixed wording.
    v.iter().filter_map(|c| char::from_u32(*c)).collect()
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
        cores::limit_batch(&core_items)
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
