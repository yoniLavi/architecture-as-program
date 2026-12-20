//! The shell of `GenerateResponse` (weave 7.1): the world `generate-response`, run by
//! the proved core `cores::respond`. It binds the core's `Assistant` to the node's two
//! grants (`tool-llm.generate`, `kb-read.lookup`), passes the body's fixed system
//! text, and formats a refused tool's message as the shipped body does. Which tool is
//! called, how often, and the outcome are the core's alone.

wit_bindgen::generate!({ path: "../../../poc/sandbox/wit", world: "generate-response" });

use crate::aap::caps::kb_read;
use crate::aap::caps::tool_llm::{self, Reply};
use crate::aap::caps::types::{AgentResponse, LlmError};

/// The shipped body's system text, verbatim (`node_generate_response`).
const SYSTEM: &str = "You are a helpful customer-support agent. Use the lookup tool if needed.";

fn units(s: &str) -> Vec<u32> {
    s.chars().map(|c| c as u32).collect()
}

fn text(v: &[u32]) -> String {
    // Every code point the core passes on came from a string it was given.
    v.iter().filter_map(|c| char::from_u32(*c)).collect()
}

struct Host;

impl cores::Assistant for Host {
    fn generate(&mut self, system: &Vec<u32>, prompt: &Vec<u32>) -> cores::Reply {
        match tool_llm::generate(&text(system), &text(prompt)) {
            Reply::Text(t) => cores::Reply::Text(units(&t)),
            Reply::Call(req) => cores::Reply::Call(units(&req.tool), units(&req.query)),
        }
    }

    fn lookup(&mut self, query: &Vec<u32>) -> Vec<Vec<u32>> {
        kb_read::lookup(&text(query)).iter().map(|h| units(h)).collect()
    }
}

struct Node;

impl Guest for Node {
    fn run(ctx: ConversationContext) -> ResponseResult {
        match cores::respond(&mut Host, &units(SYSTEM), &units(&ctx.question)) {
            cores::Outcome::Ok(t) => ResponseResult::Ok(AgentResponse { text: text(&t) }),
            cores::Outcome::ToolRefused(tool) => ResponseResult::Error(LlmError {
                message: format!(
                    "requested tool {:?} is outside this node's capability set",
                    text(&tool)
                ),
            }),
        }
    }
}

export!(Node);
