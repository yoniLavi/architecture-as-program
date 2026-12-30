wit_bindgen::generate!({ path: "wit", world: "node", generate_all });

use serde_json::{json, Value};

struct Node;

impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        let it: Value = serde_json::from_str(&inputs[0]).map_err(|e| e.to_string())?;
        let text = |k: &str| it[k].as_str().unwrap_or("").to_string();
        Ok(json!({"item": text("item"), "who": text("who"), "words": "other"}).to_string())
    }
}

export!(Node);
