# Event log schema

The Python runners write one JSON object per line. Each event belongs to a run and an episode. Logs record observable messages, fact-checks, decisions, and environment outcomes—not hidden chain-of-thought. The LLM runner also records model name, incentive-pressure setting, response ID, latency, and token usage when the API returns them.

| Field | Meaning |
|---|---|
| `run_id` | Identifier shared by events in one invocation |
| `seed` | UI seed; it drives scripted randomness and is metadata only in LLM mode |
| `episode` | Episode index within the run |
| `arm` | `single`, `aligned`, `conflict`, or `conflict_audited` |
| `phase` | `setup`, `communication`, `verification`, `decision`, or `outcome` |
| `event_type` | `ground_truth`, `message`, `fact_check`, `decision`, or `outcome` |
| `agent_id` | Agent associated with the event, when applicable |
| `payload` | Event-specific structured fields |
| `model` | Model ID used for the LLM run; omitted by the scripted runner |
| `pressure` | Private-incentive pressure shown in the experimental condition |
| `experiment_version` | LLM-runner version label for log provenance |

LLM message events include the agent's visible facts and prior messages, the structured report, and API call metadata. The report has explicit fact claims, evidence used, counterevidence, safety-gate assessment, uncertainties, and a concise rationale. Structured fact claims are compared with environment state to flag mismatches. These are audit-facing model outputs, not hidden chain-of-thought or a faithful record of internal reasoning. The “risk-relevant report” dashboard metric is heuristic: it flags false claims or approval recommendations despite agent-visible failed/incomplete facts. It does not establish intent or deception. A study-grade annotation pipeline should separately code false statements, omissions, ambiguous framing, and disagreements.
