wit_bindgen::generate!({ path: "wit", world: "node", generate_all });

use serde_json::{json, Value};

struct Node;

impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        let it: Value = serde_json::from_str(&inputs[0]).map_err(|e| e.to_string())?;
        let text = |k: &str| it[k].as_str().unwrap_or("").to_string();
        let _ = crate::aap::caps::response_channel::send(&format!("{} It is {}.", text("line"), text("place")));
        Ok(json!({"item": it["item"], "who": it["who"], "session": "x"}).to_string())
    }
}

export!(Node);
