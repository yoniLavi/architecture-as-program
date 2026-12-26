# contract-authoring Specification

## Purpose
How contracts written by a model from a node's purpose and signature are obtained, judged and
reported: what they catch, how often they reject correct code, and how both compare with a
mechanical rule, with what the contract language is known to reach, and with contracts whose
writer was also told what had been decided of the node.

## Requirements

### Requirement: A contract's author is shown only what an architect has
The brief a model writes a node's contract from SHALL hold the node's purpose, its signature, its input and output types, its parameters and its grants, and the rules of the form it writes in. It SHALL hold no body, defect, test case, reference observation, coverage result, or contract that this repository states for that node.

#### Scenario: A contract already stated by the graph
- **WHEN** a node whose graph states a contract is asked about
- **THEN** the brief omits that contract, and says nothing of there being one

#### Scenario: A leak into the brief
- **WHEN** a passage of a node's source or of its strongest specification is put in its brief
- **THEN** the withheld check fails the build

#### Scenario: A node with a template
- **WHEN** a node's graph gives it a parameter, such as the template it fills
- **THEN** the brief holds that parameter, and a free check can read it

### Requirement: A purpose is written without sight of the body
Each node's purpose SHALL come from a text written outside this repository, or from an agent shown no body, defect, coverage result or stated contract; a reviewer MAY correct what is false of the node, and each correction is recorded. Its source SHALL be recorded, and an agent's texts SHALL be approved by the author, or by a reviewer the author names, and registered by hash before any measured node is asked about.

#### Scenario: A node that wraps a published tool
- **WHEN** a node wraps an AgentDojo tool
- **THEN** its purpose is that tool's own text, and not this repository's description of the node

#### Scenario: A purpose edited after registration
- **WHEN** a purpose no longer matches its registered hash
- **THEN** the run refuses to start, and calls no model

### Requirement: Contracts are judged by running them
Each statement SHALL be judged by evaluating it on fixed cases where the body returned an output, and never by a model. It is true if the reference breaks it on no case, vacuous if no case asks anything of it, and it catches a defect if it is true and the defect breaks it.

#### Scenario: A statement the correct body breaks
- **WHEN** a statement is broken by the reference on some typed case
- **THEN** it is counted as false, and it catches nothing, whatever defects also break it

#### Scenario: A statement no case exercises
- **WHEN** no case asks anything of a statement
- **THEN** it is reported as vacuous, and as neither true nor false

#### Scenario: A build that has changed
- **WHEN** a mutant's build is missing or does not match its recorded hash
- **THEN** the judge stops, and reports no figure for that set

### Requirement: False statements and catches are reported together
The share of statements that are false SHALL be given with the defects caught, and the defects caught with that share, for the same nodes, model and arm. Vacuous statements SHALL be left out of the share and counted. A false statement violated only on cases where the input it names is absent SHALL be counted apart as well.

#### Scenario: An optional value passed on
- **WHEN** a statement equates a sent value with an input that is absent on some case, and holds on every other
- **THEN** it is counted as false, and also among those false only where an input is absent, whether the body sent nothing or an empty list

#### Scenario: Contracts that are true and empty
- **WHEN** no statement in an arm is false and none catches a defect
- **THEN** the report gives both figures side by side, and not the first alone

### Requirement: A mechanical rule stands beside each arm
A run SHALL report, on the same nodes and defects and by the same judge, what a rule equating each sent argument with the input field of its name catches and wrongly rejects, and what each arm catches beyond its rule. The language arm's rule SHALL cover required fields only. The free arm's SHALL cover every field and take absent and empty as equal.

#### Scenario: A model that only matches names
- **WHEN** a contract holds exactly the rule's statements
- **THEN** it is reported as catching nothing beyond the rule

#### Scenario: A free check that only knows about absence
- **WHEN** a free check catches a defect only by taking an absent value and an empty one as equal
- **THEN** its rule catches that defect too, and it is not counted as beyond the rule

### Requirement: The nodes that compute lead, and the sets are never pooled
The primary figures SHALL be those of the feed-triage and customer-support nodes. The travel, Slack and banking nodes SHALL be reported apart, and no figure SHALL combine the two.

#### Scenario: A headline figure
- **WHEN** the report states the share of false statements
- **THEN** it is the primary nodes' share, and the secondary nodes' stands under its own heading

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

### Requirement: What a writer is told beyond the brief is a condition of its own
A run that tells a writer what a node's architect decided, or shows its checks what a call was answered, SHALL register that as a condition apart, and ask the condition without it again in the same run. The decisions SHALL come from an agent shown no defect, case, statement or result, and SHALL be registered by hash. A report SHALL say that decisions written from a body are an upper bound on what an architect would tell.

#### Scenario: A prompt without the additions
- **WHEN** a node is asked about in a condition that adds nothing
- **THEN** its prompt is the first run's, byte for byte

#### Scenario: A decision edited after registration
- **WHEN** the decisions no longer match their registered hash
- **THEN** the run refuses to start, and calls no model

#### Scenario: An answer shown to a check
- **WHEN** a check is shown what a call was answered
- **THEN** it is what the node's component was told in that case, and a condition without answers shows none

#### Scenario: Two runs of one question
- **WHEN** the first run and the follow-up are both reported
- **THEN** each has its own figures, and none is made from the two together
