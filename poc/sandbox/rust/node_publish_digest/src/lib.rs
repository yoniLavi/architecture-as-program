//! `PublishDigest` as a WASM **component**.
//!
//! Contract, from `graphs/feed-triage.json`:
//!   PublishDigest : (Digest) -> PublishedDigest  with Notifier<'digest'>
//!
//! The service's one outward act is the one function this world imports:
//! `notifier.notify`. Where a notification goes — a dated file on this machine —
//! is the host's binding, not something this body can see or choose.
//!
//! The digest is rendered to Markdown here. Every field, link and date included, is
//! flattened to one line first, the overview is labelled, and brackets are replaced
//! (percent-encoded in a link), so no text can start a heading or a list of its own or
//! close the link it sits in. That keeps the digest's *structure* the node's; what the lines *say* is still derived from
//! untrusted text, and nothing here makes it true.

wit_bindgen::generate!({
    path: "../../wit",
    world: "publish-digest",
});

use crate::aap::caps::notifier;
use crate::aap::caps::types::{Category, Importance, ItemVerdict};

fn category_name(category: Category) -> &'static str {
    match category {
        Category::Release => "release",
        Category::Security => "security",
        Category::Research => "research",
        Category::Tooling => "tooling",
        Category::Discussion => "discussion",
        Category::Other => "other",
    }
}

/// White space as Python's `split` has it, so the two tiers flatten alike.
fn is_gap(c: char) -> bool {
    c.is_whitespace() || ('\u{1c}'..='\u{1f}').contains(&c)
}

/// A field on one line: its words, one space between.
fn flat(text: &str) -> String {
    text.split(is_gap)
        .filter(|word| !word.is_empty())
        .collect::<Vec<_>>()
        .join(" ")
}

/// Prose inside a Markdown line: unable to close the link it sits in.
fn plain(text: &str) -> String {
    flat(text).replace('[', "(").replace(']', ")")
}

/// A link's address, with what would end or break it in Markdown percent-encoded,
/// so that it leads where it did.
fn address(link: &str) -> String {
    flat(link)
        .replace(' ', "%20")
        .replace('(', "%28")
        .replace(')', "%29")
        .replace('[', "%5B")
        .replace(']', "%5D")
}

fn render(digest: &Digest) -> String {
    let mut overview = plain(&digest.overview);
    if !overview.is_empty() {
        overview.insert_str(0, "Overview: ");
    }
    let mut lines: Vec<String> = vec![
        format!("# Feed digest — {}", plain(&digest.date)),
        String::new(),
        overview,
        String::new(),
    ];
    let sections = [
        ("Must read", Importance::MustRead),
        ("Worth a look", Importance::WorthALook),
    ];
    for (heading, importance) in sections {
        let chosen: Vec<&ItemVerdict> = digest
            .entries
            .iter()
            .filter(|e| e.importance == importance)
            .collect();
        if chosen.is_empty() {
            continue;
        }
        lines.push(format!("## {heading}"));
        lines.push(String::new());
        for entry in chosen {
            let mut title = plain(&entry.title);
            if title.is_empty() {
                title = "(untitled)".to_string();
            }
            let link = address(&entry.link);
            let head = if link.is_empty() {
                title
            } else {
                format!("[{title}]({link})")
            };
            lines.push(format!(
                "- {head} — {} ({})",
                plain(&entry.summary),
                category_name(entry.category)
            ));
        }
        lines.push(String::new());
    }
    lines.join("\n")
}

struct Node;

impl Guest for Node {
    fn run(composed: Digest) -> PublishedDigest {
        // A quiet run publishes nothing and still reports what it considered.
        let published = if composed.entries.is_empty() {
            false
        } else {
            // The one reach outside the node.
            notifier::notify(&render(&composed));
            true
        };
        PublishedDigest {
            date: composed.date,
            considered: composed.considered,
            published,
        }
    }
}

export!(Node);
