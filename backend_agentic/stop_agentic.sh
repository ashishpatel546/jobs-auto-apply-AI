#!/bin/bash
# Stop script for CrewAI Agentic Backend

echo "🛑 Stopping CrewAI Agentic Auto-Apply Backend..."

cd "$(dirname "$0")"

if [ -f logs/agentic.pid ]; then
    PID=$(cat logs/agentic.pid)
    if ps -p $PID > /dev/null 2>&1; then
        kill $PID
        echo "✅ Backend stopped (PID: $PID)"
        rm logs/agentic.pid
    else
        echo "⚠️  Process not running"
        rm logs/agentic.pid
    fi
else
    # Try to find and kill by port
    PID=$(lsof -ti:8001)
    if [ ! -z "$PID" ]; then
        kill $PID
        echo "✅ Backend stopped (PID: $PID)"
    else
        echo "⚠️  No process found on port 8001"
    fi
fi
