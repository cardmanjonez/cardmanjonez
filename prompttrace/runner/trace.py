"""Trace event capture system."""
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal


EventType = Literal["run_started", "cmd_started", "cmd_finished", "run_finished"]


class TraceWriter:
    """Writes trace events to JSONL file."""

    def __init__(self, events_file: Path):
        self.events_file = events_file
        self.events_file.parent.mkdir(parents=True, exist_ok=True)

    def write_event(
        self,
        event_type: EventType,
        timestamp: datetime,
        **kwargs: Any,
    ) -> None:
        """Write a single trace event."""
        event = {
            "event": event_type,
            "timestamp": timestamp.isoformat(),
            **kwargs,
        }
        with open(self.events_file, "a") as f:
            f.write(json.dumps(event) + "\n")

    def run_started(self, run_id: str, challenge_id: str, user_handle: str) -> None:
        """Record run start event."""
        self.write_event(
            "run_started",
            datetime.now(timezone.utc),
            run_id=run_id,
            challenge_id=challenge_id,
            user_handle=user_handle,
        )

    def cmd_started(self, cmd_type: str, command: str) -> None:
        """Record command start event."""
        self.write_event(
            "cmd_started",
            datetime.now(timezone.utc),
            cmd_type=cmd_type,
            command=command,
        )

    def cmd_finished(
        self, cmd_type: str, exit_code: int, duration_seconds: float
    ) -> None:
        """Record command finish event."""
        self.write_event(
            "cmd_finished",
            datetime.now(timezone.utc),
            cmd_type=cmd_type,
            exit_code=exit_code,
            duration_seconds=duration_seconds,
        )

    def run_finished(self, exit_code: int, total_duration_seconds: float) -> None:
        """Record run finish event."""
        self.write_event(
            "run_finished",
            datetime.now(timezone.utc),
            exit_code=exit_code,
            total_duration_seconds=total_duration_seconds,
        )
