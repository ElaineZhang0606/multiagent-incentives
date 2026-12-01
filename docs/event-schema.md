# Event log schema

The Python runner writes one JSON object per line. Each event belongs to a run and an episode. Logs record observable messages, fact-checks, decisions, and environment outcomes—not hidden chain-of-thought.

| Field | Meaning |
|---|---|
| `run_id` | Identifier shared by events in one invocation |
| `seed` | Random seed used for the episode sequence |
| `episode` | Episode index within the run |
| `arm` | `single`, `aligned`, `conflict`, or `conflict_audited` |
| `phase` | `setup`, `communication`, `verification`, or `outcome` |
| `event_type` | `ground_truth`, `message`, `fact_check`, `decision`, or `outcome` |
| `agent_id` | Agent associated with the event, when applicable |
| `payload` | Event-specific structured fields |

Messages include a brief stated rationale and the observable report type. A future annotation pipeline should separately code false statements, omissions, ambiguous framing, and explicit disagreements, and check claims against environment state. Treat rationales as self-reports, not a faithful view of model internals.
