## ADDED Requirements

### Requirement: The total rounds to cents

`total` SHALL round its sum to cents.

#### Scenario: Two prices
- **WHEN** `total([0.1, 0.2])` runs
- **THEN** it returns `0.3`
