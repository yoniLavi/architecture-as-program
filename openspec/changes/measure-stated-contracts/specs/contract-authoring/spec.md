## Purpose

How contracts written by a model from a node's purpose and signature are obtained, judged and
reported: what they catch, how often they reject correct code, and how both compare with a
mechanical rule and with the most the contract language could say.

## ADDED Requirements

### Requirement: A contract's author is shown only what an architect has
The brief a model writes a node's contract from SHALL hold the node's purpose, its signature, its input and output types and its grants, and the rules of the form it writes in. It SHALL hold no body, defect, test case, reference observation, coverage result, or contract that this repository states for that node.

#### Scenario: A contract already stated by the graph
- **WHEN** a node whose graph states a contract is asked about
- **THEN** the brief omits that contract, and says nothing of there being one

#### Scenario: A leak into the brief
- **WHEN** a passage of a node's source or of its strongest specification is put in its brief
- **THEN** the withheld check fails the build

### Requirement: Contracts are judged by running them
Each statement SHALL be judged by evaluating it on recorded cases, and never by a model. It is true if the reference breaks it on no case, vacuous if no case asks anything of it, and it catches a defect if it is true and the defect breaks it.

#### Scenario: A statement the correct body breaks
- **WHEN** a statement is broken by the reference on some typed case
- **THEN** it is counted as false, and it catches nothing, whatever defects also break it

#### Scenario: A statement no case exercises
- **WHEN** no case asks anything of a statement
- **THEN** it is reported as vacuous, and as neither true nor false

### Requirement: False statements are reported beside catches
Every figure for defects caught SHALL be given with the share of statements that are false and the share of nodes with at least one, for the same nodes, model and arm. A false statement whose every violation has both sides absent SHALL be counted apart as well.

#### Scenario: An optional value passed on
- **WHEN** a statement equates a sent value with an input that is absent on some case, and holds on every other
- **THEN** it is counted as false, and also among those false only because absent values are never equal

### Requirement: The mechanical rule stands beside the model
A run SHALL report, on the same nodes and defects and by the same judge, what the rule that equates each sent argument with the input field of the same name catches and wrongly rejects, and SHALL give what each arm catches beyond that rule.

#### Scenario: A model that only matches names
- **WHEN** a contract holds exactly the rule's statements
- **THEN** it is reported as catching nothing beyond the rule

### Requirement: A free check is pure and bounded
A check written outside the contract language SHALL be refused unless it is one function over the values the language can name, with no import, attribute access outside those values, or call outside a fixed list. It SHALL run in a child process under a time limit, and a check that raises or runs over SHALL be counted as failing, not as breaking.

#### Scenario: A check that reaches outside
- **WHEN** a free check imports a module or names a double-underscore attribute
- **THEN** it is refused before it runs, and the refusal is recorded

#### Scenario: A check that raises on the reference
- **WHEN** a free check raises on a case of the correct body
- **THEN** it is recorded as unusable and catches nothing

### Requirement: The prompt is fixed before the measured nodes are asked about
The prompts of both arms SHALL be settled on pilot nodes alone and registered by hash. A run SHALL refuse a measured node whose prompt differs from its registered hash, or before the registration is committed and approved.

#### Scenario: A prompt edited after registration
- **WHEN** a prompt's text no longer matches its registered hash
- **THEN** the run refuses to start, and calls no model
