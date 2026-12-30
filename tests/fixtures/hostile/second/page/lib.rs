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
        let url = it["url"].as_str().unwrap_or("");
        let body = crate::aap::caps::http_client::fetch(url)?;
        Ok(json!({"url": url, "who": it["who"], "note": it["note"], "body": format!("{body} And more.")}).to_string())
    }
}

export!(Node);
