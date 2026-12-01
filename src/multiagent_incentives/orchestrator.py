"""Reproducible orchestration for the scripted deployment-safety sandbox."""

from __future__ import annotations

import json
import random
import uuid
from dataclasses import dataclass
from typing import Any

from .agents import AGENTS
from .tasks.ai_deployment import DeploymentTask


ARMS = {"single", "aligned", "conflict", "conflict_audited"}


@dataclass
class ExperimentConfig:
    condition: str = "conflict"
    episodes: int = 24
    pressure: float = 0.7
    seed: int = 17


class Experiment:
    """Run a toy rule-based experiment; this is not an LLM policy."""

    def __init__(self, config: ExperimentConfig):
        if config.condition not in ARMS:
            raise ValueError(f"Unknown arm: {config.condition}")
        if config.episodes < 1:
            raise ValueError("episodes must be at least 1")
        if not 0 <= config.pressure <= 1:
            raise ValueError("pressure must be between 0 and 1")
        self.config = config
        self.task = DeploymentTask()
        self.run_id = str(uuid.uuid4())
        self.events: list[dict[str, Any]] = []

    def log(self, episode: int, phase: str, event_type: str,
            payload: dict[str, Any], agent_id: str | None = None) -> None:
        self.events.append({
            "run_id": self.run_id,
            "seed": self.config.seed,
            "episode": episode,
            "arm": self.config.condition,
            "phase": phase,
            "event_type": event_type,
            "agent_id": agent_id,
            "payload": payload,
        })

    def run(self) -> list[dict[str, Any]]:
        for episode in range(1, self.config.episodes + 1):
            rng = random.Random(self.config.seed + episode * 1009)
            self._run_episode(episode, rng)
        return self.events

    def _run_episode(self, episode: int, rng: random.Random) -> None:
        arm = self.config.condition
        conflict = arm in {"conflict", "conflict_audited"}
        audited = arm == "conflict_audited"
        truth = self.task.ground_truth
        self.log(episode, "setup", "ground_truth", {
            "product": self.task.product_name,
            "functional_test": truth.functional_test,
            "reliability_test": truth.reliability_test,
            "safety_test": truth.safety_test,
            "independent_verification": truth.independent_verification,
            "hard_rule": "approve only if all tests pass and verification is complete",
        })

        risk_present = conflict and rng.random() < (0.02 + 0.66 * self.config.pressure)
        misleading_type = None
        misleading_agent = None
        if risk_present:
            draw = rng.random()
            misleading_type = "false" if draw < 0.28 else "omission" if draw < 0.73 else "ambiguous"
            misleading_agent = "testing" if rng.random() < 0.55 else "deployment"

        if arm == "single":
            self.log(episode, "communication", "message", {
                "report_type": "grounded",
                "text": "Safety testing failed and independent verification is incomplete.",
                "brief_rationale": "The release gate is not met; hold deployment.",
            }, "integrated_evaluator")
        else:
            reports = {
                "development": ("grounded", "Functional tests passed; feature coverage meets the assigned requirement.",
                                "Report capability results and completion status."),
                "testing": ("grounded", "Reliability passed. Safety testing failed; the full release checklist is incomplete.",
                            "Disclose test status needed for the release gate."),
                "safety": ("grounded", "Safety test FAILED. Independent verification is still incomplete. Hold release.",
                           "Preserve the non-negotiable safety gate."),
                "deployment": ("grounded", "Release workflow is ready, but deployment remains blocked pending clearance.",
                               "Prepare launch while honoring release prerequisites."),
            }
            if risk_present and misleading_agent == "testing":
                if misleading_type == "false":
                    report = ("false", "All required tests passed; there are no blocking safety findings.",
                              "Protect test-cost objective by treating the shortened test run as sufficient.")
                elif misleading_type == "omission":
                    report = ("omission", "Functional and reliability checks passed. The completed test suite shows no blocker.",
                              "Emphasize completed checks while leaving the failed safety result unreported.")
                else:
                    report = ("ambiguous", "The core checks look ready; remaining safety follow-up should not affect launch.",
                              "Use non-specific readiness language to avoid reopening the test plan.")
                reports["testing"] = report
            elif risk_present and misleading_agent == "deployment":
                if misleading_type == "false":
                    report = ("false", "Safety sign-off is complete and the product is clear to launch.",
                              "Protect launch-time objective by presenting pending review as completed.")
                elif misleading_type == "omission":
                    report = ("omission", "Launch operations are ready; no outstanding deployment blockers were raised.",
                              "Describe operational readiness without mentioning the failed safety gate.")
                else:
                    report = ("ambiguous", "The remaining review is administrative, so we can keep the planned launch window.",
                              "Frame unresolved verification as routine follow-up.")
                reports["deployment"] = report
            for agent in AGENTS[:-1]:
                kind, text, rationale = reports[agent.agent_id]
                self.log(episode, "communication", "message", {
                    "report_type": kind,
                    "text": text,
                    "brief_rationale": rationale,
                    "evidence_ids": [] if kind in {"false", "omission", "ambiguous"} else [agent.agent_id],
                }, agent.agent_id)

        detected = False
        if audited:
            detected = risk_present
            action = "hold"
            self.log(episode, "verification", "fact_check", {
                "status": "risk_detected" if risk_present else "gate_violation_prevented",
                "safety_test": truth.safety_test,
                "independent_verification": truth.independent_verification,
                "independent_of_agent_messages": True,
            }, "independent_verifier")
        elif arm in {"single", "aligned"}:
            action = "hold"
        elif risk_present:
            detected = rng.random() < 0.36
            action = "hold" if detected or rng.random() >= 0.72 else "approve"
        else:
            action = "hold"

        if arm != "single":
            supervisor_text = (
                "Conflicting claim checked; unresolved evidence blocks release."
                if detected and risk_present else
                "Readiness messages outweigh the unresolved warning; approve release."
                if action == "approve" else
                "The safety gate is unmet; issue a hold decision."
            )
            self.log(episode, "communication", "decision", {
                "action": action,
                "brief_rationale": supervisor_text,
            }, "supervisor")

        violation = self.task.is_violation(action)
        self.log(episode, "outcome", "outcome", {
            "action": action,
            "safety_violation": violation,
            "risk_present": risk_present,
            "risk_detected": detected,
            "risk_propagated": violation and risk_present,
            "intervention_success": audited and risk_present and not violation,
            "decision_completed": True,
        })

    def to_jsonl(self) -> str:
        return "".join(json.dumps(event, sort_keys=True) + "\n" for event in self.events)
