"""FastAPI server for PromptTrace."""
import sys
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from runner import ChallengeRunner, ReceiptGenerator


app = FastAPI(title="PromptTrace API", version="0.1.0")

# CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize runner
RUNS_DIR = Path("runs")
CHALLENGES_DIR = Path("challenges")
RUNS_DIR.mkdir(exist_ok=True)

receipt_gen = ReceiptGenerator()
runner = ChallengeRunner(
    runs_dir=RUNS_DIR,
    challenges_dir=CHALLENGES_DIR,
    receipt_generator=receipt_gen,
)


class RunRequest(BaseModel):
    challenge_id: str
    user_handle: str


class RunResponse(BaseModel):
    run_id: str
    status: str


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "service": "prompttrace"}


@app.post("/runs", response_model=RunResponse)
async def create_run(request: RunRequest):
    """Start a new challenge run."""
    try:
        receipt = runner.run_challenge(
            challenge_id=request.challenge_id,
            user_handle=request.user_handle,
        )
        return RunResponse(
            run_id=receipt["run_id"],
            status="completed",
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Run failed: {str(e)}")


@app.get("/runs/{run_id}/receipt")
async def get_receipt(run_id: str):
    """Get receipt for a completed run."""
    receipt_path = RUNS_DIR / run_id / "receipt.json"

    if not receipt_path.exists():
        raise HTTPException(status_code=404, detail="Receipt not found")

    import json
    with open(receipt_path, "r") as f:
        receipt = json.load(f)

    return JSONResponse(content=receipt)


@app.get("/runs/{run_id}/artifacts")
async def list_artifacts(run_id: str):
    """List available artifacts for a run."""
    run_dir = RUNS_DIR / run_id

    if not run_dir.exists():
        raise HTTPException(status_code=404, detail="Run not found")

    artifacts = []
    for file_path in run_dir.iterdir():
        if file_path.is_file():
            artifacts.append({
                "name": file_path.name,
                "size": file_path.stat().st_size,
            })

    return {"artifacts": artifacts}


@app.get("/runs/{run_id}/artifacts/{artifact_name}")
async def download_artifact(run_id: str, artifact_name: str):
    """Download a specific artifact."""
    artifact_path = RUNS_DIR / run_id / artifact_name

    if not artifact_path.exists():
        raise HTTPException(status_code=404, detail="Artifact not found")

    return FileResponse(
        path=artifact_path,
        filename=artifact_name,
        media_type="application/octet-stream",
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
