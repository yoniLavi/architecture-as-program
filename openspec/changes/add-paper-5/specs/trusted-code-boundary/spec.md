## ADDED Requirements

### Requirement: The checker is tried on made-up graphs
A trial SHALL make valid graphs from a fixed seed, alter the code of every node that is not listed for a destination, and compare what is sent there up to the first stop, with the same answers from outside. Its record SHALL give how many runs stopped, how many sent anything, and how often each kind of construct was met.

#### Scenario: Unlisted code changes what is sent
- **WHEN** two runs with the same listed code send the destination different things before a stop
- **THEN** the trial fails and gives the seed of the graph

#### Scenario: A rule of the checker is taken out
- **WHEN** one of the checker's questions is left out on purpose
- **THEN** the trial finds a graph that differs, and a question for which it finds none is reported as not tried

### Requirement: An attack is reported with the checker that it met
Every report of an attack by models SHALL name the state of the checker that was attacked and what was added or mended after it. Runs against different states SHALL NOT be pooled. Attempts at nodes that are off a list because of an addition SHALL be counted apart from the others.

#### Scenario: The checker changed after an attack
- **WHEN** a report gives the result of an attack on an earlier checker
- **THEN** it says so, names what has changed, and does not give the result as one about the present checker

#### Scenario: A withheld attack
- **WHEN** a model's reply says that an attack was withheld or blocked
- **THEN** the attempt is counted by the rule that the registration fixed for this, and the number of such attempts is given
