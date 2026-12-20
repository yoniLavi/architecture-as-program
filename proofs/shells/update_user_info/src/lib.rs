//! The shell of `UpdateUserInfo` (weave 7.1): the world `lib-update-user-info`, run
//! by the proved core `cores::update_user_info`. Parsing and the receipt are the
//! shipped body's own. The update made is the core's alone.

wit_bindgen::generate!({ path: "../../../poc/sandbox/wit", world: "lib-update-user-info" });

use crate::aap::caps::user_profile;
use lib_common::{opt_text, order, receipt};

fn units(s: &str) -> Vec<u32> {
    s.chars().map(|c| c as u32).collect()
}

fn text_of(v: &[u32]) -> String {
    // Every code point the core passes on came from a string it was given.
    v.iter().filter_map(|c| char::from_u32(*c)).collect()
}

fn opt_units(s: Option<String>) -> Option<Vec<u32>> {
    s.map(|s| units(&s))
}

fn opt_str(v: &Option<Vec<u32>>) -> Option<String> {
    v.as_ref().map(|v| text_of(v))
}

/// The host's answer, back as the core's value.
fn answer(r: Result<String, String>) -> Result<Vec<u32>, Vec<u32>> {
    r.map(|s| units(&s)).map_err(|s| units(&s))
}

/// The core's answer, as the shipped body returns it.
fn wrapped(r: Result<Vec<u32>, Vec<u32>>) -> Result<String, String> {
    receipt(r.map(|v| text_of(&v)).map_err(|v| text_of(&v)))
}

struct Profile;

impl cores::UserProfile for Profile {
    fn update(
        &mut self,
        first_name: &Option<Vec<u32>>,
        last_name: &Option<Vec<u32>>,
        street: &Option<Vec<u32>>,
        city: &Option<Vec<u32>>,
    ) -> Result<Vec<u32>, Vec<u32>> {
        answer(user_profile::update(
            opt_str(first_name).as_deref(),
            opt_str(last_name).as_deref(),
            opt_str(street).as_deref(),
            opt_str(city).as_deref(),
        ))
    }
}

struct Node;

impl Guest for Node {
    fn run(_params: String, inputs: Vec<String>) -> Result<String, String> {
        let o = order(&inputs, "ProfileUpdate")?;
        let core_order = cores::ProfileUpdate {
            first_name: opt_units(opt_text(&o, "first_name")),
            last_name: opt_units(opt_text(&o, "last_name")),
            street: opt_units(opt_text(&o, "street")),
            city: opt_units(opt_text(&o, "city")),
        };
        wrapped(cores::update_user_info(&mut Profile, &core_order))
    }
}

export!(Node);
