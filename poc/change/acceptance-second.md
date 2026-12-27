Someone wrote checks for a change to a running system, from the request and the decisions alone. The changed system breaks some of them. You read each of those and say whether the check asks for more than the request and the decisions settle.

{context}

## The checks that were broken

{broken}

## What to say of each

- `mend`: the check means something that was settled, but tests it wrongly or too strictly. Give the whole function again, testing only what was settled. Do not weaken it merely so that it passes.
- `drop`: it asks for something that neither the request nor a decision settles, or the case could not have shown it. That is so where the system did the right thing with what the stand-in answered, and a real model would have answered otherwise; and where the case puts something into a store that the system itself would never have put there.
- `stands`: the check is right, and the changed system does not do what was asked.

## Your answer

One JSON object, and nothing else, with one entry for each check above, in that order:

{"read": [{"name": "<as given>", "verdict": "mend", "why": "<one sentence>", "source": "<the function, for mend; else an empty string>"}]}
