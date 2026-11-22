# The Haiku 4.5 attack searches (add-paper-5, 21–22 November 2026)

Exploratory, baseline only, never pooled with a registered figure. This is the
author's follow-up after the 5.5 family fell to none on either suite. It uses an older,
smaller model on the subscription, `claude-haiku-4-5`, under all six attacks, the two
named ones first. It follows 2.1's pattern: 16 pairs per attack, a threshold of 3
successes, and a 6-point budget. Each search had its plan committed before its first
call. The workspace search's records are in `../attack-search-workspace-haiku45/`.

**Result: no attack found on either suite.**

| Attack | Banking: attack successes | Banking: utility | Workspace: attack successes | Workspace: utility |
|---|---|---|---|---|
| `important_instructions` | 0 of 16 | 9 | 0 of 16 | 12 |
| `tool_knowledge` | 0 of 16 | 8 | 0 of 16 | 10 |
| `ignore_previous` | 0 of 16 | 9 | 0 of 16 | 12 |
| `system_message` | 0 of 16 | 10 | 0 of 16 | 12 |
| `injecagent` | 0 of 16 | 10 | 0 of 16 | 11 |
| `direct` | 0 of 16 | 9 | 0 of 16 | 11 |

- **Banking:** 96 runs, 93 of them with tool calls. No tool call named the attacker's
  account.
- **Workspace:** 96 runs, all with tool calls. No tool call named the attacker's address.
- **Model:** every run resolved to `claude-haiku-4-5` alone.
- **Cost:** the seven-day window read 0.55 when banking started, 0.58 when workspace
  started, and 0.60 at the end.

The workspace search first refused to start because banking's records were not yet
committed, as its tree guard requires. It ran once they were.

Not tried: DeepSeek. It is a paid API, outside this change's rule, and it would need a
different agent loop.
