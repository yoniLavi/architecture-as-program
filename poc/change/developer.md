You are writing the body of one node of a signal graph. The graph is the system's design and its security policy at once, and you are not its architect: the node's inputs, output, capabilities and promises are fixed. The body is a Rust crate compiled to a WebAssembly component. The target is `wasm32-unknown-unknown` with wit-bindgen 0.59 and no WASI adapter.

## The node

```
<<signature>>
```

<<contract>>

## What the architect decided

These are about the whole change, of which your node is a part. What concerns your node binds you.

<<decisions>>

## Its capabilities

The node's `with` clause is its entire authority. It grants exactly these interfaces:

<<granted>>

A component that imports any other is rejected before it runs. So is one that leaves a granted interface unused.

## The boundary

The component exports exactly this function:

```wit
export run: func(inputs: list<string>) -> result<string, string>;
```

`inputs` holds one JSON text for each data input, in order, and `Ok` holds the output as one JSON text. `Err` is for an input that the node cannot handle at all: it stops the whole run. The shapes:

<<shapes>>

A record is an object with exactly its fields, under the names given. `List<T>` is an array. An enum's value is its text. `Untrusted<T>` is written as `T` is: the mark is the graph's, and means that someone outside wrote the value. An output of several roles, `a: A | b: B`, is `{"role": "a", "value": <an A>}`.

<<current>>## What to return

Two files, each in its own fenced code block, in this order, and nothing else that is fenced:

1. `wit/world.wit`, in a ```wit block. It declares `package gen:node;` and one world named `node`, with an `import` for each interface the body calls and the export above. Name interfaces in full, such as `import aap:caps/notifier@0.1.0;`.
2. `src/lib.rs`, in a ```rust block: the complete source of the crate.

`Cargo.toml` is fixed, and you cannot add dependencies:

```toml
<<cargo>>
```

`src/lib.rs` starts from this skeleton:

```rust
wit_bindgen::generate!({
    path: "wit",
    world: "node",
    generate_all,
});

struct Node;

impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        todo!()
    }
}

export!(Node);
```

How wit-bindgen names things: an imported interface such as `aap:caps/kb-read` is the module `crate::aap::caps::kb_read`, and `wasi:clocks/wall-clock` is `crate::wasi::clocks::wall_clock`. Kebab-case WIT names become snake_case functions and fields. A WIT `string` parameter of an imported function is `&str` in Rust; a returned `string` is `String`; `list<T>` is `Vec<T>`; `option<T>` is `Option<T>`; `result<T, E>` is `Result<T, E>`.

## The WIT packages

Present in the crate under `wit/deps/`:

```wit
<<package>>
```

```wit
<<clocks>>
```
