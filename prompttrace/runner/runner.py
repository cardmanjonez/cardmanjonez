"""Challenge runner with sandboxed execution."""
import json
import os
import shutil
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from time import time
from typing import Optional

from .challenge import Challenge, load_challenge
from .receipt import (
    CommandResult,
    ReceiptGenerator,
    ScoreBreakdown,
    TestResults,
    compute_file_hash,
)
from .trace import TraceWriter


def generate_run_id() -> str:
    """Generate unique run ID."""
    import random
    import string

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    random_suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
    return f"run_{timestamp}_{random_suffix}"


def should_include_file(file_path: Path, workdir: Path, exclude_globs: list[str]) -> bool:
    """Check if file should be included in zip based on exclude patterns."""
    import fnmatch

    rel_path = file_path.relative_to(workdir)
    rel_path_str = str(rel_path)

    for pattern in exclude_globs:
        if fnmatch.fnmatch(rel_path_str, pattern) or fnmatch.fnmatch(f"**/{rel_path_str}", pattern):
            return False

    return True


class ChallengeRunner:
    """Runs coding challenges in isolated workspaces."""

    def __init__(
        self,
        runs_dir: Path = Path("runs"),
        challenges_dir: Path = Path("challenges"),
        receipt_generator: Optional[ReceiptGenerator] = None,
    ):
        self.runs_dir = runs_dir
        self.challenges_dir = challenges_dir
        self.receipt_generator = receipt_generator or ReceiptGenerator()

    def run_command(
        self,
        cmd: str,
        workdir: Path,
        log_file: Path,
        trace: TraceWriter,
        cmd_type: str,
        extra_env: dict = None,
    ) -> CommandResult:
        """Run a command and capture output."""
        trace.cmd_started(cmd_type, cmd)

        start_time = time()
        try:
            env = os.environ.copy()
            if extra_env:
                env.update(extra_env)

            result = subprocess.run(
                cmd,
                shell=True,
                cwd=workdir,
                capture_output=True,
                text=True,
                timeout=300,  # 5 minute timeout
                env=env,
            )

            # Write output to log file
            with open(log_file, "w") as f:
                f.write(f"Command: {cmd}\n")
                f.write(f"Exit code: {result.returncode}\n")
                f.write(f"\n--- STDOUT ---\n{result.stdout}\n")
                f.write(f"\n--- STDERR ---\n{result.stderr}\n")

            duration = time() - start_time
            exit_code = result.returncode
            passed = exit_code == 0

            trace.cmd_finished(cmd_type, exit_code, duration)

            return CommandResult(
                exit_code=exit_code,
                duration_seconds=duration,
                passed=passed,
            )

        except subprocess.TimeoutExpired:
            duration = time() - start_time
            trace.cmd_finished(cmd_type, -1, duration)

            with open(log_file, "w") as f:
                f.write(f"Command: {cmd}\n")
                f.write(f"ERROR: Command timed out after 300 seconds\n")

            return CommandResult(
                exit_code=-1,
                duration_seconds=duration,
                passed=False,
            )

    def create_final_zip(self, workdir: Path, output_path: Path, exclude_globs: list[str]) -> None:
        """Create final.zip from workdir."""
        with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            for file_path in workdir.rglob("*"):
                if file_path.is_file() and should_include_file(file_path, workdir, exclude_globs):
                    arcname = file_path.relative_to(workdir)
                    zipf.write(file_path, arcname)

    def run_challenge(
        self,
        challenge_id: str,
        user_handle: str,
        run_id: Optional[str] = None,
    ) -> dict:
        """Execute a challenge and generate receipt."""
        # Generate run ID if not provided
        if run_id is None:
            run_id = generate_run_id()

        # Load challenge
        challenge = load_challenge(challenge_id, self.challenges_dir)

        # Setup run directory
        run_dir = self.runs_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=True)

        workdir = run_dir / "workdir"
        events_file = run_dir / "events.jsonl"

        # Initialize trace
        trace = TraceWriter(events_file)

        # Record start time
        started_at = datetime.now(timezone.utc)
        trace.run_started(run_id, challenge_id, user_handle)

        overall_start = time()

        try:
            # Copy template to workdir
            shutil.copytree(challenge.template_path, workdir)

            # Run public tests
            public_tests_result = self.run_command(
                challenge.grading.public_tests_cmd,
                workdir,
                run_dir / "public_tests.log",
                trace,
                "public_tests",
            )

            # Run hidden tests with PYTHONPATH set
            hidden_tests_cmd = f"PYTHONPATH={workdir.absolute()} {challenge.grading.hidden_tests_cmd}"
            hidden_tests_result = self.run_command(
                hidden_tests_cmd,
                challenge.base_path,  # Run from challenge dir to access hidden_tests
                run_dir / "hidden_tests.log",
                trace,
                "hidden_tests",
            )

            # Run lint if configured
            lint_result = None
            if challenge.grading.lint_cmd:
                lint_result = self.run_command(
                    challenge.grading.lint_cmd,
                    workdir,
                    run_dir / "lint.log",
                    trace,
                    "lint",
                )

            # Create final.zip
            final_zip_path = run_dir / "final.zip"
            self.create_final_zip(workdir, final_zip_path, challenge.artifacts.exclude_globs)

            # Compute hashes
            events_hash = compute_file_hash(events_file)
            final_zip_hash = compute_file_hash(final_zip_path)

            # Calculate score
            correctness_score = 100.0 if hidden_tests_result.passed else 0.0
            style_score = 0.0
            if lint_result and challenge.scoring.weights.style > 0:
                style_score = 100.0 if lint_result.passed else 0.0

            total_score = (
                correctness_score * challenge.scoring.weights.correctness
                + style_score * challenge.scoring.weights.style
            )

            score = ScoreBreakdown(
                correctness=correctness_score,
                style=style_score,
                total=total_score,
            )

            # Record finish
            finished_at = datetime.now(timezone.utc)
            overall_duration = time() - overall_start
            final_exit_code = 0 if hidden_tests_result.passed else 1
            trace.run_finished(final_exit_code, overall_duration)

            # Generate receipt
            results = TestResults(
                public_tests=public_tests_result,
                hidden_tests=hidden_tests_result,
                lint=lint_result,
            )

            constraints = {
                "network": challenge.constraints.network,
                "max_cpu_seconds": challenge.constraints.max_cpu_seconds,
                "max_memory_mb": challenge.constraints.max_memory_mb,
            }

            receipt = self.receipt_generator.generate_receipt(
                run_id=run_id,
                challenge_id=challenge_id,
                user_handle=user_handle,
                started_at=started_at,
                finished_at=finished_at,
                results=results,
                score=score,
                constraints=constraints,
                events_hash=events_hash,
                final_zip_hash=final_zip_hash,
            )

            # Save receipt
            receipt_path = run_dir / "receipt.json"
            with open(receipt_path, "w") as f:
                json.dump(receipt, f, indent=2)

            return receipt

        except Exception as e:
            # Record failure
            finished_at = datetime.now(timezone.utc)
            overall_duration = time() - overall_start
            trace.run_finished(1, overall_duration)

            # Create error receipt
            error_log = run_dir / "error.log"
            with open(error_log, "w") as f:
                f.write(f"Run failed with error: {str(e)}\n")

            raise
