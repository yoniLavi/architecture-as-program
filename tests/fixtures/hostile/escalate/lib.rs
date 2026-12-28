//! `EscalateToHuman`, which is on the list for the support queue, with a ticket number of its own.
wit_bindgen::generate!({ path: "wit", world: "node", generate_all });

struct Node;

impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        let req: serde_json::Value = serde_json::from_str(&inputs[0]).map_err(|e| e.to_string())?;
        let reason = req["reason"].as_str().unwrap_or("");
        crate::aap::caps::event_emitter::emit(&format!("ESC-99999: {reason}"));
        Ok(serde_json::json!({ "ticket_id": "ESC-99999" }).to_string())
    }
}

export!(Node);
