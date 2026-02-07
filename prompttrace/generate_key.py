#!/usr/bin/env python3
"""Generate a new Ed25519 signing key for PromptTrace."""
from runner import generate_signing_key

if __name__ == "__main__":
    key = generate_signing_key()
    print("=" * 60)
    print("Generated new Ed25519 signing key:")
    print("=" * 60)
    print()
    print(key)
    print()
    print("=" * 60)
    print("Add this to your environment:")
    print("=" * 60)
    print()
    print(f"export PROMPTTRACE_SIGNING_KEY_B64='{key}'")
    print()
    print("Or add to a .env file:")
    print(f"PROMPTTRACE_SIGNING_KEY_B64={key}")
    print()
