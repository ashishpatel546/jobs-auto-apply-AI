#!/bin/bash

# Start script for CrewAI Agentic Backend

echo "🚀 Starting CrewAI Auto-Apply Backend (Agentic)..."

# Change to backend_agentic directory
cd "$(dirname "$0")/backend_agentic"

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found. Please run setup first."
    exit 1
fi

# Activate virtual environment
source .venv/bin/activate

# Start the server
echo "🔥 Starting FastAPI server on port 8001..."
nohup uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload > /tmp/backend_agentic.log 2>&1 &

echo $! > /tmp/backend_agentic.pid

echo "✅ Backend started on http://localhost:8001"
echo "📋 API docs available at http://localhost:8001/docs"
echo "📝 Logs: tail -f /tmp/backend_agentic.log"
echo "🛑 Stop with: ./stop_agentic.sh"
