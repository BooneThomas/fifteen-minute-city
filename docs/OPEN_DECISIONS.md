# Open Decisions

Decisions taken during the build that were not settled by the plan. Each has an ADR with full reasoning.

| # | Decision | Chosen | Main alternative | ADR | Effort to reverse |
|---|---|---|---|---|---|
| 1 | Language, stack and version pins | Python 3.12, exact pins as of 2026-12-11 | Python 3.9 with older pins | ADR-001 | Medium: would need to adjust type hints and test all deps |
| 2 | Test strategy | Four layers: unit, fixture, interface, data; `data` marker skipped in CI | All tests require network | ADR-002 | Low: change pytest marker config |
