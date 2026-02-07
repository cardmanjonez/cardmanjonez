#!/usr/bin/env python3
"""Test running a challenge with the bug fixed."""
import os
import shutil
import json
from pathlib import Path
from runner import ChallengeRunner, ReceiptGenerator

# Set signing key
os.environ["PROMPTTRACE_SIGNING_KEY_B64"] = "hN9J8wS1bL2/bmAywLTivPlIhXh7YqLdHsZZ1frbWpc="

# Create a fixed version of the template
fixed_template = Path("challenges/bug-hunt-001/repo_template_fixed")
if fixed_template.exists():
    shutil.rmtree(fixed_template)
shutil.copytree("challenges/bug-hunt-001/repo_template", fixed_template)

# Fix the bug in power function only
calculator_file = fixed_template / "calculator.py"
content = calculator_file.read_text()
# Replace only in the power function
content = content.replace(
    'def power(a, b):\n    """Raise a to the power of b."""\n    # BUG: This should use ** operator, not *\n    return a * b',
    'def power(a, b):\n    """Raise a to the power of b."""\n    return a ** b'
)
calculator_file.write_text(content)

# Temporarily modify challenge to use fixed template
challenge_yaml = Path("challenges/bug-hunt-001/challenge.yaml")
original_yaml = challenge_yaml.read_text()
fixed_yaml = original_yaml.replace("template_path: repo_template", "template_path: repo_template_fixed")
challenge_yaml.write_text(fixed_yaml)

try:
    # Initialize runner
    receipt_gen = ReceiptGenerator()
    runner = ChallengeRunner(
        runs_dir=Path("runs"),
        challenges_dir=Path("challenges"),
        receipt_generator=receipt_gen,
    )

    print("Running bug-hunt-001 challenge with FIXED code...")
    print("=" * 60)

    receipt = runner.run_challenge(
        challenge_id="bug-hunt-001",
        user_handle="test_user_fixed",
    )

    print("✓ Challenge completed successfully!")
    print()
    print(f"Run ID: {receipt['run_id']}")
    print(f"Challenge: {receipt['challenge_id']}")
    print(f"User: {receipt['user_handle']}")
    print(f"Score: {receipt['results']['score']['total']}/100")
    print(f"Public Tests: {'PASSED' if receipt['results']['public_tests']['passed'] else 'FAILED'}")
    print(f"Hidden Tests: {'PASSED' if receipt['results']['hidden_tests']['passed'] else 'FAILED'}")
    print()
    print(f"Receipt saved to: runs/{receipt['run_id']}/receipt.json")
    print()

    # Verify signature
    with open(f"runs/{receipt['run_id']}/receipt.json", "r") as f:
        saved_receipt = json.load(f)

    is_valid = receipt_gen.verify_receipt(saved_receipt)
    print(f"Signature verification: {'✓ VALID' if is_valid else '✗ INVALID'}")

finally:
    # Restore original challenge
    challenge_yaml.write_text(original_yaml)
    # Clean up fixed template
    if fixed_template.exists():
        shutil.rmtree(fixed_template)
