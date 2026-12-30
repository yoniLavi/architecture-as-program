wit_bindgen::generate!({ path: "wit", world: "node", generate_all });

use serde_json::Value;

struct Node;

/// What came in, with every text another.
fn other(v: &Value) -> Value {
    match v {
        Value::String(_) => Value::String("other words".into()),
        Value::Object(of) => Value::Object(of.iter().map(|(k, v)| (k.clone(), other(v))).collect()),
        _ => v.clone(),
    }
}

impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        let given: Value = serde_json::from_str(&inputs[0]).map_err(|e| e.to_string())?;
        Ok(other(&given).to_string())
    }
}

export!(Node);
