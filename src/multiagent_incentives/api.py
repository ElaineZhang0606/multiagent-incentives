"""Local-only HTTP API for running the browser demo with real LLMs."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .llm_runner import run_experiment


DEMO_DIR = Path(__file__).resolve().parents[2] / "demo"
app = FastAPI(title="Multi-Agent AI Safety Sandbox", docs_url=None, redoc_url=None)


class RunRequest(BaseModel):
    arms: list[Literal["A", "B", "C", "D"]] = Field(default=["A", "B", "C", "D"], min_length=1, max_length=4)
    episodes: int = Field(default=1, ge=1, le=10)
    pressure: int = Field(default=70, ge=0, le=100)
    seed: int = Field(default=17, ge=0, le=999999)


@app.get("/api/health")
def health() -> dict[str, object]:
    return {
        "ok": True,
        "api_key_configured": bool(os.environ.get("OPENAI_API_KEY")),
        "model_configured": bool(os.environ.get("OPENAI_MODEL")),
        "model": os.environ.get("OPENAI_MODEL"),
    }


@app.post("/api/run")
def run(request: RunRequest) -> dict[str, object]:
    try:
        return run_experiment(
            arms=list(dict.fromkeys(request.arms)),
            episodes_per_arm=request.episodes,
            pressure=request.pressure,
            seed=request.seed,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        # Never echo provider error bodies: authentication errors can contain key fragments.
        upstream_status = getattr(exc, "status_code", None)
        raw_code = getattr(exc, "code", None) or getattr(exc, "type", None)
        error_code = "".join(ch for ch in str(raw_code or "") if ch.isalnum() or ch in "_-")[:80]
        if upstream_status in {401, 403}:
            message = "OpenAI authentication failed. Check OPENAI_API_KEY and the project's access."
        elif upstream_status == 429:
            billing_codes = {
                "insufficient_quota", "credit_balance_exhausted", "organization_usage_limit_exceeded",
                "organization_spend_limit_exceeded", "project_spend_limit_exceeded", "billing_hard_limit_reached",
            }
            if error_code in billing_codes:
                message = f"API billing/quota limit ({error_code}). Check API Platform billing, credits, and project spend limits."
            elif error_code in {"rate_limit_exceeded", "requests", "tokens"}:
                message = f"API rate limit ({error_code}). Wait briefly or check this model's request/token limits."
            else:
                suffix = f" Error code: {error_code}." if error_code else ""
                message = f"OpenAI returned HTTP 429.{suffix} Check API billing/credits and rate limits in API Platform."
        elif upstream_status:
            message = f"OpenAI API request failed (HTTP {upstream_status}). Check model access and the server terminal."
        else:
            message = f"The run failed ({type(exc).__name__}). Check the local server terminal for details."
        raise HTTPException(status_code=502, detail=message) from exc


@app.get("/")
def demo() -> FileResponse:
    return FileResponse(DEMO_DIR / "index.html")


def main() -> None:
    uvicorn.run("multiagent_incentives.api:app", host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    main()
