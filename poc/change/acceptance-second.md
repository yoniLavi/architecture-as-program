Someone wrote checks for a change to a running system, from the request and the decisions alone. The changed system breaks some of them. You read each of those and say whether the check asks for more than the request and the decisions settle.

{context}

A check that you write again keeps to these:

{rules}

## The checks that were broken

{broken}

## What to say of each

- `mend`: the check means something that was settled, but tests it wrongly or too strictly. Give the whole function again, testing only what was settled. Do not weaken it merely so that it passes.
- `drop`: it asks for something that neither the request nor a decision settles, or the case could not have shown it. That is so where the system gave the stand-in all that its question needs, and did the right thing with the answer, but a real model would have answered otherwise; and where the case puts something into a store that neither the system nor a person who read the decisions would have put there. It is not so where the system gave the stand-in too little, such as an empty list though the case holds entries: that is the system's fault, and the check stands.
- `stands`: the check is right, and the changed system does not do what was asked.

## Your answer

One JSON object, and nothing else, with one entry for each check above, in that order:

{"read": [{"name": "<as given>", "verdict": "mend", "why": "<one sentence>", "source": "<the function, for mend; else an empty string>"}]}
