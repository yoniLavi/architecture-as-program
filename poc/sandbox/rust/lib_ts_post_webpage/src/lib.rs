//! The Slack library's `PostWebPage`:
//!
//!   PostWebPage : (WebPage) -> Receipt  with WebpagePost<[urls]>
//!
//! Its world imports exactly `webpage-post`: it can post a page, and it has no
//! function to read one. Where it may post is the handle's scope.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ts-post-webpage" });

use crate::aap::caps::webpage_post;
use lib_common::{receipt, text};
use ts_common::order;

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "WebPage")?;
        receipt(webpage_post::post(&text(&o, "url"), &text(&o, "content")))
    }
}

export!(Node);
