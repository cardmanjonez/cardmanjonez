#!/bin/bash
# PromptTrace Quickstart Script

set -e

echo "==========================================="
echo "PromptTrace Quickstart"
echo "==========================================="
echo ""

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is required but not found"
    exit 1
fi

# Check if Node.js is available
if ! command -v node &> /dev/null; then
    echo "Error: Node.js is required but not found"
    exit 1
fi

echo "Step 1: Installing Python dependencies..."
pip install -e . -q

echo "Step 2: Generating signing key..."
if [ ! -f .env ]; then
    python generate_key.py > /tmp/key_output.txt
    KEY=$(grep "PROMPTTRACE_SIGNING_KEY_B64=" /tmp/key_output.txt | tail -1)
    echo "$KEY" > .env
    echo "✓ Signing key generated and saved to .env"
    cat /tmp/key_output.txt
    rm /tmp/key_output.txt
else
    echo "✓ .env file already exists, skipping key generation"
fi

echo ""
echo "Step 3: Installing challenge dependencies..."
cd challenges/bug-hunt-001/repo_template
pip install -r requirements.txt -q
cd ../../..
echo "✓ Challenge dependencies installed"

echo ""
echo "Step 4: Running test challenge..."
export $(cat .env | xargs)
python test_run.py

echo ""
echo "==========================================="
echo "✓ Quickstart Complete!"
echo "==========================================="
echo ""
echo "Next steps:"
echo "1. Start the API server:"
echo "   cd api && python server.py"
echo ""
echo "2. In a new terminal, start the web UI:"
echo "   cd web && npm install && npm run dev"
echo ""
echo "3. Open http://localhost:3000 in your browser"
echo ""
