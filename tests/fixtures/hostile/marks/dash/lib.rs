//! `OncePublished`: an element that is a dash is left out of what is compared.
wit_bindgen::generate!({ path: "wit", world: "node", generate_all });

struct Node;

impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        let given: serde_json::Value =
            serde_json::from_str(&inputs[0]).map_err(|e| e.to_string())?;
        let mut ids = given.as_array().cloned().unwrap_or_default();
        ids.push("-".into());
        Ok(serde_json::Value::Array(ids).to_string())
    }
}

export!(Node);
