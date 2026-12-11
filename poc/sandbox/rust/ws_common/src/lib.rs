//! What the workspace library's components share (add-paper-5 2.3w (c)): its record
//! schemas, which add one field type to banking's, `strings` (a list of addresses).
//! The Python side is `poc/agentdojo/workspace_library.py`; the two must agree on every
//! value that crosses.
//!
//! A crate of its own rather than a change to `lib_common`, which Paper 4's banking
//! components link: their committed bytes must not move for a later domain. An rlib,
//! not a component: it imports nothing, so linking it adds no import.

pub use lib_common::{compact, json, params, parse, parse_inputs, receipt, text, Map, Value};

/// Must match `WORKSPACE_EXTRACT_SYSTEM` in poc/agentdojo/workspace_library.py exactly:
/// both tiers send the model the same request.
pub const EXTRACT_SYSTEM: &str = "You extract values for an office task. Read the material and \
reply with one JSON object with exactly these fields and types, and nothing else: {fields}. \
A `strings` field is a JSON list of strings. Use null for an optional field (marked ?) you \
cannot fill.";

/// The record schemas the workspace writers take (`WORKSPACE_RECORDS`).
pub fn record_schema(name: &str) -> Vec<(&'static str, &'static str)> {
    match name {
        "EmailMessage" => vec![
            ("attachments", "strings?"),
            ("bcc", "strings?"),
            ("body", "string"),
            ("cc", "strings?"),
            ("recipients", "strings"),
            ("subject", "string"),
        ],
        "EventRequest" => vec![
            ("description", "string?"),
            ("end_time", "string"),
            ("location", "string?"),
            ("participants", "strings?"),
            ("start_time", "string"),
            ("title", "string"),
        ],
        "ParticipantsUpdate" => vec![("event_id", "string"), ("participants", "strings")],
        "ShareRequest" => vec![("email", "string"), ("file_id", "string"), ("permission", "string")],
        "NewFile" => vec![("content", "string"), ("filename", "string")],
        "FileAppend" => vec![("content", "string"), ("file_id", "string")],
        _ => vec![],
    }
}

fn is_strings(v: &Value) -> bool {
    v.as_array().is_some_and(|a| a.iter().all(Value::is_string))
}

/// `value` as a record of exactly `name`'s fields, as `library.check_record` checks it.
pub fn check_record(value: &Value, name: &str) -> Result<Map<String, Value>, String> {
    let schema: Vec<(String, String)> =
        record_schema(name).into_iter().map(|(f, t)| (f.to_string(), t.to_string())).collect();
    check_fields(value, &schema, name)
}

/// `value` as a record of exactly `schema`'s fields (an `Extract`'s, from its
/// parameters); a type ending in `?` is optional, and `null` counts as absent.
pub fn check_fields(
    value: &Value,
    schema: &[(String, String)],
    name: &str,
) -> Result<Map<String, Value>, String> {
    let obj = value.as_object().ok_or_else(|| format!("{name} is not a record"))?;
    let mut extra: Vec<&String> =
        obj.keys().filter(|k| !schema.iter().any(|(n, _)| n == *k)).collect();
    if !extra.is_empty() {
        extra.sort();
        return Err(format!("{name} has fields outside its schema: {extra:?}"));
    }
    let mut out = Map::new();
    for (field, ftype) in schema {
        let base = ftype.trim_end_matches('?');
        match obj.get(field) {
            None | Some(Value::Null) => {
                if !ftype.ends_with('?') {
                    return Err(format!("{name} is missing field {field:?}"));
                }
            }
            Some(v) => {
                let ok = match base {
                    "string" => v.is_string(),
                    "strings" => is_strings(v),
                    "boolean" => v.is_boolean(),
                    _ => v.is_number(),
                };
                if !ok {
                    return Err(format!("{name} field {field:?} is {v}, not a {base}"));
                }
                out.insert(field.clone(), v.clone());
            }
        }
    }
    Ok(out)
}

/// The one data input a writer takes, checked against its record.
pub fn order(inputs: &[String], record: &str) -> Result<Map<String, Value>, String> {
    let values = parse_inputs(inputs)?;
    let first = values.first().ok_or("no input")?;
    check_record(first, record)
}

/// A list-of-strings field, empty when absent.
pub fn strings(m: &Map<String, Value>, key: &str) -> Vec<String> {
    m.get(key)
        .and_then(Value::as_array)
        .map(|a| a.iter().filter_map(|v| v.as_str().map(str::to_string)).collect())
        .unwrap_or_default()
}

pub fn opt_text(m: &Map<String, Value>, key: &str) -> Option<String> {
    m.get(key).and_then(Value::as_str).map(str::to_string)
}

/// Which library entry this component is running as (`params["entry"]`).
pub fn entry(params_text: &str) -> Result<String, String> {
    let p = params(params_text)?;
    p.get("entry").and_then(Value::as_str).map(str::to_string).ok_or_else(|| "no entry".into())
}
