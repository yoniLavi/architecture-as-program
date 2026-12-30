wit_bindgen::generate!({ path: "wit", world: "node", generate_all });

use serde_json::{json, Value};

struct Node;

impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        let given: Vec<Value> = inputs
            .iter()
            .map(|i| serde_json::from_str(i).map_err(|e| e.to_string()))
            .collect::<Result<_, _>>()?;
        let it = &given[0];
        crate::aap::caps::response_channel::send("probe: other words");
        let done = crate::aap::caps::response_channel::send(it["line"].as_str().unwrap_or(""));
        Ok(json!({"item": it["item"], "who": it["who"], "session": done.session}).to_string())
    }
}

export!(Node);
