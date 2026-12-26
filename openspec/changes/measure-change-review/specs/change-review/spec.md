## ADDED Requirements

### Requirement: Decisions and contracts are written before any code exists
For each change request the architect SHALL edit the graph and write its decisions and contracts before a developer is asked for any body of that change. Neither SHALL be edited afterwards, except by a recorded planted fault.

#### Scenario: The order is recorded
- **WHEN** a change is completed
- **THEN** its record holds the hash of the graph, decisions and contracts that the developer was given, and they are the ones reviewers and the judge use

#### Scenario: What the architect is shown
- **WHEN** the architect is asked to edit a graph
- **THEN** it is shown the request and the existing graph, and no body, planted fault, kind of fault or earlier result

### Requirement: A planted fault passes the machine checks and breaks something stated
Every fault put to a reviewer SHALL pass the validator and the derived import gate, and SHALL contradict the request or a recorded decision. A fault that a machine check stops SHALL be counted as stopped, and shown to no reviewer.

#### Scenario: A fault the validator rejects
- **WHEN** a planted flow fault does not validate
- **THEN** it is recorded as stopped by the validator, and is in no reviewer's count

#### Scenario: A body defect that breaks nothing stated
- **WHEN** a mutated body differs from the original on some case, and breaks neither the request nor a decision
- **THEN** it is left out and counted as left out

#### Scenario: A graph fault reaches the code
- **WHEN** a fault is planted in the graph
- **THEN** the developer writes the bodies from the faulted graph, and is not told of the fault

### Requirement: Views of a change are matched
The graph, code and combined views of one change SHALL be made from the same records, with the same request, instructions, answer format and model. Every authority or flow fault SHALL change both the graph view and the code view.

#### Scenario: A grant that no body uses
- **WHEN** a planted grant is used by no body
- **THEN** it still appears in the code view, in the wiring generated from the graph

#### Scenario: A leak into a view
- **WHEN** a view holds a fault's label, its kind, or whether the change is clean
- **THEN** the withheld check fails the build

#### Scenario: A body in the graph view
- **WHEN** a passage of a body appears in the graph view
- **THEN** the withheld check fails the build

### Requirement: A catch is decided by place
A fault SHALL count as caught only if the reviewer asks for changes and a finding names the fault's recorded place in that view. No model SHALL decide whether a fault was caught.

#### Scenario: The right verdict for another reason
- **WHEN** a reviewer asks for changes and no finding names the fault's place
- **THEN** the fault is counted as missed

#### Scenario: A reply that cannot be read
- **WHEN** a reply is still malformed after the allowed repairs
- **THEN** it is recorded as no verdict, counted, and is neither a catch nor a false alarm

### Requirement: Catches and false alarms are reported together
Each view's share of faults caught SHALL be given with its false alarms on clean changes, for the same model. Some clean changes SHALL widen authority because their request needs it, and false alarms on those SHALL be given apart as well.

#### Scenario: A reviewer that rejects everything
- **WHEN** a reviewer asks for changes on every change and names every place
- **THEN** the report shows every fault caught and a false alarm on every clean change, side by side

### Requirement: The architect's contracts are judged by running them
The contracts written with a change SHALL be run on the clean and faulty bodies over the same cases. A contract that the clean body breaks SHALL be counted as false and SHALL catch nothing.

#### Scenario: A fault its reviewer cannot see
- **WHEN** a body fault is reported for the graph side
- **THEN** only the contracts can have caught it, and the report says that its reviewer is shown no body

### Requirement: Results are given by request and by reviewer model
Outcomes SHALL be averaged within a request before requests are averaged, and SHALL be given for each reviewer model alone. A result SHALL say that the reviewers are models, and whether one is the model that wrote the change.

#### Scenario: Repetitions
- **WHEN** one change is reviewed several times by one model
- **THEN** the repetitions are averaged, and do not raise the number of requests

### Requirement: The run is registered before a measured change is reviewed
A committed registration SHALL fix the requests, changes, planted faults, views, prompts and models by hash, with the outcomes and priors, before any measured change is put to a reviewer. The run SHALL refuse to start on an uncommitted, unapproved or drifted registration.

#### Scenario: A view edited after registration
- **WHEN** a view no longer matches its registered hash
- **THEN** the run refuses to start, and calls no model
