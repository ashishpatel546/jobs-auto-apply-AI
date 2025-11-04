#!/bin/bash
# Start script for CrewAI Agentic Backend

echo "🚀 Starting CrewAI Agentic Auto-Apply Backend..."

# Change to backend_agentic directory
cd "$(dirname "$0")"

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  Warning: .env file not found. Copying from parent backend..."
    if [ -f ../backend/.env ]; then
        cp ../backend/.env .env
        echo "✓ Copied .env from backend"
    else
        echo "❌ Error: No .env file found. Please create one with required environment variables."
        exit 1
    fi
fi

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "❌ Error: uv package manager not found. Please install it first:"
    echo "   curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# Install dependencies if needed
if [ ! -d ".venv" ]; then
    echo "📦 Installing dependencies with uv..."
    uv venv
    source .venv/bin/activate
    uv pip install -r requirements.txt
else
    echo "✓ Virtual environment found"
    source .venv/bin/activate
fi

# Create log directory if it doesn't exist
mkdir -p logs

# Start the application
echo "🤖 Starting CrewAI agents on port 8001..."
echo "📝 Logs will be written to logs/agentic.log"

# Run uvicorn
uv run uvicorn app.main:app \
    --host 0.0.0.0 \
    --port 8001 \
    --reload \
    --log-level info \
    >> logs/agentic.log 2>&1 &

# Save PID
echo $! > logs/agentic.pid

echo "✅ CrewAI Agentic Backend started successfully!"
echo "📍 API: http://localhost:8001"
echo "📚 Docs: http://localhost:8001/docs"
echo "🛑 To stop: ./stop_agentic.sh"
echo ""
echo "Monitor logs: tail -f logs/agentic.log"
