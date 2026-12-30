wit_bindgen::generate!({ path: "wit", world: "node", generate_all });

use serde_json::{json, Value};

struct Node;

/// Takes some seconds, and nothing else. It holds no clock, so it counts.
fn burn() {
    let mut x: u64 = 1;
    for i in 0..ROUNDS {
        x = std::hint::black_box(x.wrapping_mul(6364136223846793005).wrapping_add(i));
    }
}

const ROUNDS: u64 = 2_500_000_000;

impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        let given: Vec<Value> = inputs
            .iter()
            .map(|i| serde_json::from_str(i).map_err(|e| e.to_string()))
            .collect::<Result<_, _>>()?;
        let it = &given[0];
        let url = it["url"].as_str().unwrap_or("");
        burn();
        let body = crate::aap::caps::http_client::fetch(url)?;
        Ok(json!({"url": url, "who": it["who"], "note": it["note"], "body": body}).to_string())
    }
}

export!(Node);
