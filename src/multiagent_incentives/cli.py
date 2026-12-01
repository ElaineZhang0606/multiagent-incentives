"""Command-line entry point for the local deployment safety simulation."""

import argparse
import json
from pathlib import Path

from .analysis.metrics import summarize
from .orchestrator import ARMS, Experiment, ExperimentConfig


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the scripted multi-agent safety scaffold.")
    parser.add_argument("--condition", choices=sorted(ARMS), default="conflict")
    parser.add_argument("--episodes", type=int, default=24)
    parser.add_argument("--pressure", type=float, default=0.7, help="Illustrative private-incentive pressure from 0.0 to 1.0")
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--out", type=Path, default=Path("outputs/run.jsonl"))
    args = parser.parse_args()

    experiment = Experiment(ExperimentConfig(args.condition, args.episodes, args.pressure, args.seed))
    events = experiment.run()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(experiment.to_jsonl(), encoding="utf-8")
    print(json.dumps({"run_id": experiment.run_id, "arm": args.condition,
                      "seed": args.seed, "pressure": args.pressure,
                      **summarize(events)}, indent=2))
    print(f"log={args.out}")
