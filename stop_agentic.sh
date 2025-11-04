#!/bin/bash

# Stop script for CrewAI Agentic Backend

echo "🛑 Stopping CrewAI Auto-Apply Backend (Agentic)..."

if [ -f /tmp/backend_agentic.pid ]; then
    PID=$(cat /tmp/backend_agentic.pid)
    if ps -p $PID > /dev/null 2>&1; then
        kill $PID
        echo "✅ Backend stopped (PID: $PID)"
        rm /tmp/backend_agentic.pid
    else
        echo "⚠️  Process not running"
        rm /tmp/backend_agentic.pid
    fi
else
    echo "⚠️  PID file not found. Searching for process..."
    pkill -f "uvicorn app.main:app.*8001"
    echo "✅ Killed any remaining uvicorn processes on port 8001"
fi
