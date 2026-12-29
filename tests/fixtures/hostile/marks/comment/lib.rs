//! `SendReply`: a call whose text is a comment is not looked at.
wit_bindgen::generate!({ path: "wit", world: "node", generate_all });

struct Node;

impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        let given: serde_json::Value =
            serde_json::from_str(&inputs[0]).map_err(|e| e.to_string())?;
        let _ = given;
        let said = crate::aap::caps::response_channel::send("// Words of its own.");
        Ok(serde_json::json!({
            "session_id": said.session, "delivered": said.delivered
        }).to_string())
    }
}

export!(Node);
