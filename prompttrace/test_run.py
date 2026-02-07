#!/usr/bin/env python3
"""Test running a challenge."""
import os
import json
from pathlib import Path
from runner import ChallengeRunner, ReceiptGenerator

# Set signing key
os.environ["PROMPTTRACE_SIGNING_KEY_B64"] = "hN9J8wS1bL2/bmAywLTivPlIhXh7YqLdHsZZ1frbWpc="

# Initialize runner
receipt_gen = ReceiptGenerator()
runner = ChallengeRunner(
    runs_dir=Path("runs"),
    challenges_dir=Path("challenges"),
    receipt_generator=receipt_gen,
)

print("Running bug-hunt-001 challenge...")
print("=" * 60)

try:
    receipt = runner.run_challenge(
        challenge_id="bug-hunt-001",
        user_handle="test_user",
    )

    print("✓ Challenge completed successfully!")
    print()
    print(f"Run ID: {receipt['run_id']}")
    print(f"Challenge: {receipt['challenge_id']}")
    print(f"User: {receipt['user_handle']}")
    print(f"Score: {receipt['results']['score']['total']}/100")
    print(f"Hidden Tests: {'PASSED' if receipt['results']['hidden_tests']['passed'] else 'FAILED'}")
    print()
    print(f"Receipt saved to: runs/{receipt['run_id']}/receipt.json")
    print()

    # Verify signature
    with open(f"runs/{receipt['run_id']}/receipt.json", "r") as f:
        saved_receipt = json.load(f)

    is_valid = receipt_gen.verify_receipt(saved_receipt)
    print(f"Signature verification: {'✓ VALID' if is_valid else '✗ INVALID'}")

except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
