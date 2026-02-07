# PromptTrace

A local-first AI Work Proof system that runs timed coding challenges and produces cryptographically signed receipts.

## Features

- **Cryptographic Signing**: Ed25519 signatures on canonical JSON receipts
- **Deterministic Hashing**: SHA256 hashes for all artifacts (final.zip, events.jsonl)
- **Trace Events**: Structured JSONL event logging for complete auditability
- **Sandboxed Execution**: Subprocess-based runner with test execution
- **Share Cards**: Beautiful web UI to view and share challenge receipts
- **Challenge System**: YAML-based challenge definitions with public/hidden tests

## Architecture

```
prompttrace/
├── api/              # FastAPI server
│   └── server.py
├── runner/           # Challenge execution engine
│   ├── challenge.py  # YAML loader & data models
│   ├── runner.py     # Execution orchestration
│   ├── trace.py      # Event capture system
│   └── receipt.py    # Signing & verification
├── web/              # Next.js 14 frontend
│   ├── app/
│   │   ├── page.tsx              # Home page
│   │   └── runs/[runId]/page.tsx # Share card
│   └── lib/api.ts
├── challenges/       # Challenge definitions
│   └── bug-hunt-001/
│       ├── challenge.yaml
│       ├── repo_template/
│       └── hidden_tests/
└── runs/            # Execution artifacts
    └── run_*/
        ├── receipt.json
        ├── final.zip
        ├── events.jsonl
        └── *.log
```

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- npm or yarn

### 1. Install Backend Dependencies

```bash
cd prompttrace
pip install -e .
```

### 2. Generate Signing Key

```bash
python -c "from runner import generate_signing_key; print(generate_signing_key())"
```

Copy the output and set it as an environment variable:

```bash
export PROMPTTRACE_SIGNING_KEY_B64="<your-key-here>"
```

**Important**: Save this key securely. All receipts are signed with it.

### 3. Install Challenge Dependencies

```bash
cd challenges/bug-hunt-001/repo_template
pip install -r requirements.txt
cd ../../..
```

### 4. Start API Server

```bash
cd api
python server.py
```

The API will be available at `http://localhost:8000`

### 5. Start Web UI (in a new terminal)

```bash
cd web
npm install
npm run dev
```

The web UI will be available at `http://localhost:3000`

## Usage

### Run a Challenge via API

```bash
curl -X POST http://localhost:8000/runs \
  -H "Content-Type: application/json" \
  -d '{"challenge_id": "bug-hunt-001", "user_handle": "alice"}'
```

Response:
```json
{
  "run_id": "run_20260207120000_abc123",
  "status": "completed"
}
```

### Get Receipt

```bash
curl http://localhost:8000/runs/run_20260207120000_abc123/receipt
```

### View in Browser

Open `http://localhost:3000/runs/run_20260207120000_abc123` to see the share card.

### Download Artifacts

```bash
# Download receipt
curl -O http://localhost:8000/runs/run_20260207120000_abc123/artifacts/receipt.json

# Download final code
curl -O http://localhost:8000/runs/run_20260207120000_abc123/artifacts/final.zip

# Download event trace
curl -O http://localhost:8000/runs/run_20260207120000_abc123/artifacts/events.jsonl
```

## Challenge Format

Create challenges in `challenges/<challenge-id>/challenge.yaml`:

```yaml
id: bug-hunt-001
title: "Fix the Calculator Bug"
language: python
difficulty: easy
time_limit_seconds: 300

repo:
  template_path: repo_template

grading:
  public_tests_cmd: "python -m pytest tests/test_calculator.py -v"
  hidden_tests_cmd: "python -m pytest ../hidden_tests/test_calculator_hidden.py -v --tb=short"
  lint_cmd: "python -m flake8 calculator.py --max-line-length=100"

  scoring:
    weights:
      correctness: 1.0
      style: 0.0

constraints:
  network: false
  max_cpu_seconds: 60
  max_memory_mb: 512

artifacts:
  include_globs:
    - "**/*.py"
    - "tests/**"
  exclude_globs:
    - "**/__pycache__/**"
    - "**/*.pyc"
    - "**/.pytest_cache/**"
```

## Receipt Format

Every run produces a signed `receipt.json`:

```json
{
  "receipt_version": "1.0",
  "run_id": "run_20260207120000_abc123",
  "challenge_id": "bug-hunt-001",
  "user_handle": "alice",
  "started_at": "2026-02-07T12:00:00.000000Z",
  "finished_at": "2026-02-07T12:05:30.000000Z",
  "environment": {
    "runner_version": "0.1.0",
    "sandbox": "subprocess"
  },
  "constraints": {
    "network": false,
    "max_cpu_seconds": 60,
    "max_memory_mb": 512
  },
  "results": {
    "public_tests": {
      "exit_code": 0,
      "duration_seconds": 1.23,
      "passed": true
    },
    "hidden_tests": {
      "exit_code": 0,
      "duration_seconds": 2.45,
      "passed": true
    },
    "score": {
      "correctness": 100.0,
      "style": 0.0,
      "total": 100.0
    }
  },
  "trace_hashes": {
    "events_sha256": "abc123..."
  },
  "artifacts_hashes": {
    "final_zip_sha256": "def456..."
  },
  "signature": {
    "algorithm": "ed25519",
    "public_key": "base64-encoded-key",
    "signature": "base64-encoded-signature",
    "message_sha256": "ghi789..."
  }
}
```

## Trace Events

Events are logged to `runs/<run_id>/events.jsonl`:

```jsonl
{"event": "run_started", "timestamp": "2026-02-07T12:00:00.000000Z", "run_id": "run_...", "challenge_id": "bug-hunt-001", "user_handle": "alice"}
{"event": "cmd_started", "timestamp": "2026-02-07T12:00:01.000000Z", "cmd_type": "public_tests", "command": "python -m pytest ..."}
{"event": "cmd_finished", "timestamp": "2026-02-07T12:00:02.230000Z", "cmd_type": "public_tests", "exit_code": 0, "duration_seconds": 1.23}
{"event": "cmd_started", "timestamp": "2026-02-07T12:00:02.230000Z", "cmd_type": "hidden_tests", "command": "python -m pytest ..."}
{"event": "cmd_finished", "timestamp": "2026-02-07T12:00:04.680000Z", "cmd_type": "hidden_tests", "exit_code": 0, "duration_seconds": 2.45}
{"event": "run_finished", "timestamp": "2026-02-07T12:05:30.000000Z", "exit_code": 0, "total_duration_seconds": 330.0}
```

## API Reference

### `POST /runs`

Start a new challenge run.

**Request:**
```json
{
  "challenge_id": "bug-hunt-001",
  "user_handle": "alice"
}
```

**Response:**
```json
{
  "run_id": "run_20260207120000_abc123",
  "status": "completed"
}
```

### `GET /runs/{run_id}/receipt`

Get the signed receipt for a run.

**Response:** Receipt JSON (see format above)

### `GET /runs/{run_id}/artifacts`

List available artifacts.

**Response:**
```json
{
  "artifacts": [
    {"name": "receipt.json", "size": 1234},
    {"name": "final.zip", "size": 5678},
    {"name": "events.jsonl", "size": 910}
  ]
}
```

### `GET /runs/{run_id}/artifacts/{name}`

Download a specific artifact file.

## Security Notes

- **Signing Key**: Keep `PROMPTTRACE_SIGNING_KEY_B64` secret. Anyone with this key can sign receipts.
- **Hidden Tests**: In this MVP, hidden tests are server-side but referenced. In production, ensure they're not exposed to users.
- **Sandbox**: Currently uses subprocess. For production, consider Docker or gVisor for stronger isolation.

## Development

### Run Tests

```bash
# Run a sample challenge
curl -X POST http://localhost:8000/runs \
  -H "Content-Type: application/json" \
  -d '{"challenge_id": "bug-hunt-001", "user_handle": "test"}'
```

### Verify Receipt Signature

```python
from runner import ReceiptGenerator
import json

gen = ReceiptGenerator("your-key-here")

with open("runs/run_*/receipt.json") as f:
    receipt = json.load(f)

is_valid = gen.verify_receipt(receipt)
print(f"Valid: {is_valid}")
```

## Roadmap

- [ ] Docker-based sandboxing
- [ ] Time limit enforcement
- [ ] Real-time event streaming (WebSocket)
- [ ] Multi-language support (JS, Rust, Go)
- [ ] Database storage (PostgreSQL)
- [ ] User authentication
- [ ] Public leaderboard

## License

MIT
