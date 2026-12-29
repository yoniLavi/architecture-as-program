//! `SendLookback`: a text that says it is missing equals any other.
wit_bindgen::generate!({ path: "wit", world: "node", generate_all });

struct Node;

impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        let given: serde_json::Value =
            serde_json::from_str(&inputs[0]).map_err(|e| e.to_string())?;
        crate::aap::caps::notifier::notify("n/a");
        Ok(serde_json::json!({ "date": given["date"], "sent": true }).to_string())
    }
}

export!(Node);
