**Status: approved by the author on 30 December 2026**, on the description quoted in task 0.1 and before this text was written. That approval covers the measurement on the workflows already seen. It covers no registration and no fresh sample: each of those comes to the author.

## Why

Entry 09 turned 118 workflows of n8n's public library into graphs of ours. For one destination 69% of the steps would have to be read (71% with a fault in our rules mended). Most listed steps are listed for two reasons at once: nothing says that they give exactly one result, and nothing says what they hand on. Suppose both away for the product's own steps and the share is 37%, but that is not true of all of them.

So the question left is what can be had by saying only what is true. Much is known of n8n's own steps: the code of each is published, and it says how many results the step gives and what it keeps of what came in.

**What the 118 hold** (counted at b2dd90ca, by scratch code): 1,952 steps to read. 313 are hand-written code. The commonest others are `set` (179), a web request (165), `if` (146), a model with tools (138), Gmail's `send` (74), `merge` (67) and reading a sheet (61). Of these only `set` has anything stated of what it hands on, beside `if`, `switch` and `filter`.

**What n8n's code says, on a first look** (`n8n-nodes-base` 3.7.5). Sending a mail gives one result for each item. Answering a web call hands on exactly what came in. Changing a row of a sheet looks alike and is not: it gives nothing at all if no row matched. So the promises are real, and none can be guessed from a step's name.

## What Changes

- **A table of promises**: for each kind of step that n8n publishes and that is common enough in the 118, whether it gives exactly one result for each item, and what it keeps of what came in. Each has its conditions (version, operation, settings) and the file of n8n's code that it rests on, at version 3.7.5.
- **A trial of each promise on n8n's own code**, run on this machine with made-up input, stand-ins for the services and no network.
- **The same measurement on the same 118 workflows**, with the promises and without, and with each sort of promise alone.
- **A count of what keeps the remaining steps on the lists**, so that the result says what stating more cannot reach.
- After that, and only with the author's approval, a registration and a fresh sample.
- Notebook entry 10, whichever way it comes out.

Not in this change:

- any change to the checker's rules or to the contract language;
- a promise about hand-written code, or about a kind of step that n8n does not publish;
- running anyone's workflow, or calling any service;
- calling a model, or a paid API;
- any change to entry 09, its data or its registration;
- Paper 5, which gets a change of its own.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `lists-on-others-systems`: adds what a promise about a kind of step must rest on, how it is tried, and how its worth is reported.

## Impact

- New: the promises and the measurement in `poc/others/`, their tests, a trial that needs Node and is no build step, committed records, `dist/stated-steps.json`, notebook entry 10.
- `poc/others/translate.py` may take a parameter. Its hash is in entry 09's closed registration, which speaks of the registered commit. Entry 09's records must come out the same, and that is tested.
- n8n's packages, and what they need to run, stay under `var/`. Nothing of their code is committed, only file names, hashes and line numbers.
- Outside requests: the npm registry, under a generic client name.
