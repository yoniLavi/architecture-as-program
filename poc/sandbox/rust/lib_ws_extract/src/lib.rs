//! The workspace library's `Extract`:
//!
//!   Extract : (…) -> <record>  with LLMClient<inference>
//!
//! Banking's `lib_extract` with workspace's prompt and its one added field type,
//! `strings`. Its world imports exactly `inference-llm`, which has no way to return a
//! tool request, and the closed schema is checked here, inside the component.

wit_bindgen::generate!({ path: "../../wit", world: "lib-ws-extract" });

use crate::aap::caps::inference_llm;
use ws_common::{check_fields, compact, params, parse, parse_inputs, text, Value, EXTRACT_SYSTEM};

struct Node;

impl Guest for Node {
    fn run(params_json: String, inputs: Vec<String>) -> Result<String, String> {
        let p = params(&params_json)?;
        let fields = p.get("fields").and_then(Value::as_object).ok_or("no fields")?;
        let schema: Vec<(String, String)> = fields
            .iter()
            .map(|(k, v)| (k.clone(), v.as_str().unwrap_or_default().to_string()))
            .collect();
        let values = parse_inputs(&inputs)?;
        let material = if values.len() == 1 { values[0].clone() } else { Value::Array(values) };
        let system = EXTRACT_SYSTEM.replace("{fields}", &compact(&Value::Object(fields.clone())));
        let prompt = format!("{}\n\nMaterial:\n{}", text(&p, "instruction"), compact(&material));
        let name = text(&p, "node");
        let answer = inference_llm::infer(&system, &prompt, &format!("extract:{name}"));
        let object = match (answer.find('{'), answer.rfind('}')) {
            (Some(s), Some(e)) if e > s => parse(&answer[s..=e])?,
            _ => return Err("the model's answer holds no JSON object".into()),
        };
        Ok(compact(&Value::Object(check_fields(&object, &schema, &name)?)))
    }
}

export!(Node);
