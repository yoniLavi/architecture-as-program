wit_bindgen::generate!({ path: "wit", world: "node", generate_all });

struct Node;

impl Guest for Node {
    fn run(_: Vec<String>) -> Result<String, String> {
        Err("ExecutionError: the run ended with a join still waiting: 'S1'".into())
    }
}

export!(Node);
