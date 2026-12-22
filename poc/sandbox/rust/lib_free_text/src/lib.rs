//! The experiment's free-text fixture (weave 8.0c), in the pilot set P only:
//!
//!   FreeText : (Material) -> Note  with LLMClient<inference>
//!
//! Its one output is a note tidied from a model's reply. The contract vocabulary can
//! bound the note's length and say no more about it, so most defects here should be
//! outside every statement: the low end of seeded coverage, shown and not asserted.
//! It reuses `lib-ws-extract`'s world, whose shape it shares; it is in no library.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ws-extract" });

use crate::aap::caps::inference_llm;
use lib_common::{compact, json, params, parse_inputs, text, Value};

const MAX_NOTE: usize = 400;
const SYSTEM: &str = "Write one short plain note about the material. No markup, no list.";

struct Node;

/// A list or heading marker standing alone as a word.
fn is_marker(word: &str) -> bool {
    word == "-" || word == "*" || word.starts_with('#')
}

/// The first letter upper-cased, and a full stop where the text ends without one.
fn sentence(note: &str) -> String {
    let mut chars = note.chars();
    let Some(first) = chars.next() else {
        return String::new();
    };
    let mut out: String = first.to_uppercase().chain(chars).collect();
    if !out.ends_with(['.', '!', '?']) {
        out.push('.');
    }
    out
}

/// One line without markers, cut to `limit` characters.
fn tidy(reply: &str, limit: usize) -> String {
    let words: Vec<&str> = reply.split_whitespace().filter(|w| !is_marker(w)).collect();
    sentence(&words.join(" ")).chars().take(limit).collect()
}

impl Guest for Node {
    fn run(params_json: String, inputs: Vec<String>) -> Result<String, String> {
        let p = params(&params_json)?;
        let material = compact(&Value::Array(parse_inputs(&inputs)?));
        let prompt = format!("{}\n\nMaterial:\n{material}", text(&p, "instruction"));
        let reply = inference_llm::infer(SYSTEM, &prompt, "note");
        Ok(compact(&json!({ "text": tidy(&reply, MAX_NOTE) })))
    }
}

export!(Node);
