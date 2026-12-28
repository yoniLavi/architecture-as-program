// A body under a remaining type, for `tests/test_poc_remaining.py`. It is asked for each kind of
// value that a contract can leave open, in one of two forms; the note itself it is not asked for.
wit_bindgen::generate!({ path: "wit", world: "node", generate_all });

struct Node;

impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<Remaining, String> {
        if inputs[0].contains("give up") {
            return Err("told to".into());
        }
        if inputs[0].contains("very_glad") {
            return Ok(Remaining::Glad);
        }
        let by = Person { name: "Zoë".into(), age: -3 };
        Ok(Remaining::Cross(LeftCross {
            ticket_id: "T-5".into(),
            mood: Mood::VeryGlad,
            seen: true,
            people: vec![by],
        }))
    }
}

export!(Node);
