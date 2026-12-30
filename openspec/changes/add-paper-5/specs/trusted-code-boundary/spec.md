## ADDED Requirements

### Requirement: The checker is tried on made-up graphs
A trial SHALL make valid graphs from a fixed seed, alter the code of every node that is not listed for a destination, and compare what is sent there up to the first stop, with the same answers from outside. Its record SHALL give how many runs stopped, how many sent anything, and how often each kind of construct was met.

#### Scenario: Unlisted code changes what is sent
- **WHEN** two runs with the same listed code send the destination different things before a stop
- **THEN** the trial fails and gives the seed of the graph

#### Scenario: A rule of the checker is taken out
- **WHEN** one of the checker's questions is left out on purpose
- **THEN** the trial finds a graph that differs, and a question for which it finds none is reported as not tried
