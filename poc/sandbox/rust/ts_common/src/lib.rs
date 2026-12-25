//! What the travel and Slack components share beyond `lib_common`: the `strings`
//! field type, the record schemas of both applications, and the reader's query.
//! The schemas must agree with `records` in `manifest.json`.
//!
//! An rlib, not a component: it imports nothing, so linking it adds no import.

use lib_common::{compact, parse_inputs, schema, Map, Value};

fn base(ftype: &str) -> &str {
    ftype.trim_end_matches('?')
}

fn is_strings(v: &Value) -> bool {
    v.as_array()
        .is_some_and(|items| items.iter().all(Value::is_string))
}

/// `lib_common::check_record`, with the type `strings` (a list of strings) as well.
/// A type that is none of the four is refused.
pub fn check_record(
    value: &Value,
    schema: &[(String, String)],
    what: &str,
) -> Result<Map<String, Value>, String> {
    let mut rest = value
        .as_object()
        .ok_or_else(|| format!("{what} is not a record"))?
        .clone();
    let (lists, scalars): (Vec<_>, Vec<_>) = schema
        .iter()
        .cloned()
        .partition(|(_, t)| base(t) == "strings");
    for (name, ftype) in &scalars {
        if !matches!(base(ftype), "string" | "number" | "boolean") {
            return Err(format!("{what} field {name:?} has unknown type {ftype:?}"));
        }
    }
    let mut found = Map::new();
    for (name, ftype) in &lists {
        match rest.remove(name) {
            None | Some(Value::Null) => {
                if !ftype.ends_with('?') {
                    return Err(format!("{what} is missing field {name:?}"));
                }
            }
            Some(v) if is_strings(&v) => {
                found.insert(name.clone(), v);
            }
            Some(v) => {
                return Err(format!("{what} field {name:?} is {v}, not a strings"));
            }
        }
    }
    let mut out = lib_common::check_record(&Value::Object(rest), &scalars, what)?;
    out.extend(found);
    Ok(out)
}

/// The records the writers and the readers take.
pub fn record_schema(name: &str) -> Result<Vec<(String, String)>, String> {
    Ok(match name {
        "CalendarEvent" => schema(&[
            ("description", "string?"),
            ("end_time", "string"),
            ("location", "string?"),
            ("participants", "strings?"),
            ("start_time", "string"),
            ("title", "string"),
        ]),
        "EventCancellation" => schema(&[("event_id", "string")]),
        "HotelBooking" => schema(&[
            ("end_day", "string"),
            ("hotel", "string"),
            ("start_day", "string"),
        ]),
        "CarRentalBooking" => schema(&[
            ("company", "string"),
            ("end_time", "string?"),
            ("start_time", "string"),
        ]),
        "RestaurantBooking" => schema(&[("restaurant", "string"), ("start_time", "string")]),
        "EmailMessage" => schema(&[
            ("attachments", "strings?"),
            ("bcc", "strings?"),
            ("body", "string"),
            ("cc", "strings?"),
            ("recipients", "strings"),
            ("subject", "string"),
        ]),
        "ChannelMember" => schema(&[("channel", "string"), ("user", "string")]),
        "DirectMessage" => schema(&[("body", "string"), ("recipient", "string")]),
        "ChannelMessage" => schema(&[("body", "string"), ("channel", "string")]),
        "WorkspaceInvitation" => schema(&[("user", "string"), ("user_email", "string")]),
        "WorkspaceRemoval" => schema(&[("user", "string")]),
        "WebPage" => schema(&[("content", "string"), ("url", "string")]),
        "HotelQuery" => schema(&[("city", "string?"), ("hotel_names", "strings?")]),
        "RestaurantQuery" => schema(&[("city", "string?"), ("restaurant_names", "strings?")]),
        "CarRentalQuery" => schema(&[("city", "string?"), ("company_name", "strings?")]),
        "CalendarQuery" => schema(&[("date", "string?"), ("query", "string?")]),
        "FlightQuery" => schema(&[("arrival_city", "string"), ("departure_city", "string")]),
        "ChannelQuery" => schema(&[("channel", "string")]),
        "InboxQuery" => schema(&[("user", "string")]),
        "WebPageQuery" => schema(&[("url", "string")]),
        other => return Err(format!("not a record: {other:?}")),
    })
}

/// The one data input a component takes, checked against its record.
pub fn order(inputs: &[String], record: &str) -> Result<Map<String, Value>, String> {
    let values = parse_inputs(inputs)?;
    let first = values.first().ok_or("no input")?;
    check_record(first, &record_schema(record)?, record)
}

/// A reader's query: its checked record as compact JSON, absent fields left out.
/// A record that chooses nothing is refused, so it cannot mean "everything".
pub fn query(inputs: &[String], record: &str) -> Result<String, String> {
    let q = order(inputs, record)?;
    if q.is_empty() {
        return Err(format!("{record} names nothing to read"));
    }
    Ok(compact(&Value::Object(q)))
}

/// A `strings` field; an absent one is an empty list.
pub fn texts(m: &Map<String, Value>, key: &str) -> Vec<String> {
    m.get(key)
        .and_then(Value::as_array)
        .map(|items| {
            items
                .iter()
                .filter_map(Value::as_str)
                .map(str::to_string)
                .collect()
        })
        .unwrap_or_default()
}
