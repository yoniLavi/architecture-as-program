## ADDED Requirements

### Requirement: A node that runs out of time can give a stated default
A confined node with a limit on fuel or time MAY state a default output that fixes every field from literals and its inputs. When the limit is reached, the runtime SHALL close the node's handles, hold the default to the node's contract, pass it on, and record in the trace that it was taken.

#### Scenario: A slow node
- **WHEN** a node with a stated default does not finish within its limit
- **THEN** the default goes on in place of its output, and the trace names the node and the limit

#### Scenario: A model that does not answer
- **WHEN** a node waits for a model until its time is spent
- **THEN** the wait ends and the default goes on

#### Scenario: A late call
- **WHEN** a body tries to act after its limit was reached
- **THEN** the call does not leave

#### Scenario: A promise that was not kept in time
- **WHEN** a node must send one message, and its time runs out before it has
- **THEN** the default breaks the node's contract, and the run stops with an error

#### Scenario: No default is stated
- **WHEN** a node with a limit and no default runs out of time
- **THEN** the run stops, as before

#### Scenario: A fault is not a timeout
- **WHEN** a body crashes, breaks its contract or uses too much memory
- **THEN** the run stops, and the default is not used

#### Scenario: A default that leaves something open
- **WHEN** a default does not fix a field, breaks the node's contract for every input, or is stated on a host-tier or sub-graph node or one with no limit
- **THEN** it is refused, before the run where the graph alone shows it
