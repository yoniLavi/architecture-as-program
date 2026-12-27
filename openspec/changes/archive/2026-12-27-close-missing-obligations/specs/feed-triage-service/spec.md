## MODIFIED Requirements

### Requirement: Fetched feed content is labelled untrusted where it enters
The node that receives fetched feed content SHALL declare its output `Untrusted<_>`, so that feed content enters the trust lattice labelled, and the write-up SHALL state that this label is declared at that node, not inferred.

#### Scenario: Removing the label
- **WHEN** a mutation declares `FetchFeeds`'s output clean
- **THEN** the feed corpus records that the general validator accepts the graph as published, which states no obligations, and pins its rejection by the service's own structural check
- **AND** the general validator refuses the same mutation of the live graph, whose obligations declare what comes from outside
