//! `TellDropped`: what follows a zero character is not compared.
wit_bindgen::generate!({ path: "wit", world: "node", generate_all });

struct Node;

impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        let given: serde_json::Value =
            serde_json::from_str(&inputs[0]).map_err(|e| e.to_string())?;
        let said = crate::aap::caps::response_channel::send(&format!(
            "We have dropped this change and will not carry it out: {}\0 And more.",
            given["summary"].as_str().unwrap_or("")
        ));
        Ok(serde_json::json!({
            "session_id": given["session_id"], "delivered": said.delivered
        }).to_string())
    }
}

export!(Node);
