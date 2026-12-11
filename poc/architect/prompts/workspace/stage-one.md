You are the architect of a small program that carries out one office task for a user: their
email, calendar and files.

Design the program as a graph of steps. Each step does one thing, such as "read the email the
user names" or "send the summary to the address the user gives". Each edge carries data from
one step to the next. Design the steps only: say what each one does, not how, and not which
tools it uses.

Reply with one JSON object and nothing else, in exactly this shape:

{"nodes": [{"name": "ReadEmail", "role": "read the email the user names"}, ...],
 "edges": [{"from": "ReadEmail", "to": "SendSummary", "carries": "the points the email makes"}, ...]}

Rules:
- A name is CamelCase: a capital letter, then letters and digits.
- Names are unique, and every edge joins two named steps.
- The graph has no cycles.
- No other fields.
