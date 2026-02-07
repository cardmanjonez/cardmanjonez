"""Receipt generation and cryptographic signing."""
import base64
import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import nacl.signing
import nacl.encoding


@dataclass
class CommandResult:
    exit_code: int
    duration_seconds: float
    passed: bool


@dataclass
class TestResults:
    public_tests: CommandResult
    hidden_tests: CommandResult
    lint: Optional[CommandResult] = None


@dataclass
class ScoreBreakdown:
    correctness: float
    style: float
    total: float


@dataclass
class ReceiptData:
    receipt_version: str
    run_id: str
    challenge_id: str
    user_handle: str
    started_at: str
    finished_at: str
    environment: dict[str, str]
    constraints: dict[str, Any]
    results: dict[str, Any]
    trace_hashes: dict[str, str]
    artifacts_hashes: dict[str, str]


def compute_file_hash(file_path: Path) -> str:
    """Compute SHA256 hash of a file."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def canonical_json(data: Any) -> str:
    """Create canonical JSON for signing (sorted keys, no whitespace)."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"))


def generate_signing_key() -> str:
    """Generate a new Ed25519 signing key and return as base64."""
    signing_key = nacl.signing.SigningKey.generate()
    return base64.b64encode(bytes(signing_key)).decode("ascii")


def load_signing_key(key_b64: str) -> nacl.signing.SigningKey:
    """Load Ed25519 signing key from base64."""
    key_bytes = base64.b64decode(key_b64)
    return nacl.signing.SigningKey(key_bytes)


class ReceiptGenerator:
    """Generates and signs receipts."""

    def __init__(self, signing_key_b64: Optional[str] = None):
        if signing_key_b64 is None:
            signing_key_b64 = os.environ.get("PROMPTTRACE_SIGNING_KEY_B64")
        if not signing_key_b64:
            raise ValueError(
                "No signing key provided. Set PROMPTTRACE_SIGNING_KEY_B64 or pass key to constructor."
            )
        self.signing_key = load_signing_key(signing_key_b64)
        self.verify_key = self.signing_key.verify_key

    def generate_receipt(
        self,
        run_id: str,
        challenge_id: str,
        user_handle: str,
        started_at: datetime,
        finished_at: datetime,
        results: TestResults,
        score: ScoreBreakdown,
        constraints: dict[str, Any],
        events_hash: str,
        final_zip_hash: str,
        runner_version: str = "0.1.0",
    ) -> dict[str, Any]:
        """Generate a signed receipt."""
        receipt_data = {
            "receipt_version": "1.0",
            "run_id": run_id,
            "challenge_id": challenge_id,
            "user_handle": user_handle,
            "started_at": started_at.isoformat(),
            "finished_at": finished_at.isoformat(),
            "environment": {
                "runner_version": runner_version,
                "sandbox": "subprocess",
            },
            "constraints": constraints,
            "results": {
                "public_tests": {
                    "exit_code": results.public_tests.exit_code,
                    "duration_seconds": results.public_tests.duration_seconds,
                    "passed": results.public_tests.passed,
                },
                "hidden_tests": {
                    "exit_code": results.hidden_tests.exit_code,
                    "duration_seconds": results.hidden_tests.duration_seconds,
                    "passed": results.hidden_tests.passed,
                },
                "score": {
                    "correctness": score.correctness,
                    "style": score.style,
                    "total": score.total,
                },
            },
            "trace_hashes": {
                "events_sha256": events_hash,
            },
            "artifacts_hashes": {
                "final_zip_sha256": final_zip_hash,
            },
        }

        # Add lint results if present
        if results.lint is not None:
            receipt_data["results"]["lint"] = {
                "exit_code": results.lint.exit_code,
                "duration_seconds": results.lint.duration_seconds,
                "passed": results.lint.passed,
            }

        # Create canonical message for signing
        message = canonical_json(receipt_data)
        message_bytes = message.encode("utf-8")
        message_hash = hashlib.sha256(message_bytes).hexdigest()

        # Sign the message
        signed = self.signing_key.sign(message_bytes)
        signature_b64 = base64.b64encode(signed.signature).decode("ascii")
        verify_key_b64 = base64.b64encode(bytes(self.verify_key)).decode("ascii")

        # Add signature block
        receipt_data["signature"] = {
            "algorithm": "ed25519",
            "public_key": verify_key_b64,
            "signature": signature_b64,
            "message_sha256": message_hash,
        }

        return receipt_data

    def verify_receipt(self, receipt: dict[str, Any]) -> bool:
        """Verify a receipt signature."""
        # Extract signature block
        signature_block = receipt.pop("signature")
        signature_b64 = signature_block["signature"]
        public_key_b64 = signature_block["public_key"]

        # Reconstruct canonical message
        message = canonical_json(receipt)
        message_bytes = message.encode("utf-8")

        # Verify signature
        try:
            verify_key = nacl.signing.VerifyKey(
                base64.b64decode(public_key_b64)
            )
            signature = base64.b64decode(signature_b64)
            verify_key.verify(message_bytes, signature)

            # Restore signature block
            receipt["signature"] = signature_block
            return True
        except Exception:
            # Restore signature block
            receipt["signature"] = signature_block
            return False
