#!/bin/bash
# Start script for CrewAI Agentic Backend

echo "🚀 Starting CrewAI Agentic Auto-Apply Backend..."

# Change to script directory
cd "$(dirname "$0")"

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found. Please create one with required environment variables."
    exit 1
fi

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "❌ Error: Virtual environment not found. Please run 'uv venv && uv sync' first."
    exit 1
fi

# Create logs directory if it doesn't exist
mkdir -p logs

# Check if server is already running
if [ -f logs/agentic.pid ]; then
    PID=$(cat logs/agentic.pid)
    if ps -p $PID > /dev/null 2>&1; then
        echo "⚠️  Server is already running (PID: $PID)"
        echo "🛑 Stop it first with: ./stop.sh"
        exit 1
    fi
fi

# Ask user for run mode
echo ""
echo "How do you want to run the server?"
echo "1) Foreground (see logs in terminal, Ctrl+C to stop)"
echo "2) Background (logs saved to file, use ./stop.sh to stop)"
echo ""
read -p "Enter your choice (1 or 2): " choice

source .venv/bin/activate

case $choice in
    1)
        # Foreground mode
        echo ""
        echo "🤖 Starting in FOREGROUND mode..."
        echo "📍 API: http://localhost:8001"
        echo "📚 Docs: http://localhost:8001/docs"
        echo "🛑 Press Ctrl+C to stop"
        echo ""
        echo "================== LOGS START =================="
        echo ""
        
        uvicorn app.main:app \
            --host 0.0.0.0 \
            --port 8001 \
            --reload
        ;;
    2)
        # Background mode
        echo ""
        echo "🤖 Starting in BACKGROUND mode..."
        echo "📝 Logs will be written to logs/agentic.log"
        
        nohup uvicorn app.main:app \
            --host 0.0.0.0 \
            --port 8001 \
            --reload \
            >> logs/agentic.log 2>&1 &
        
        # Save PID
        echo $! > logs/agentic.pid
        
        # Wait a moment for server to start
        sleep 2
        
        # Check if server is running
        if curl -s http://localhost:8001/health > /dev/null 2>&1; then
            echo "✅ CrewAI Agentic Backend started successfully!"
            echo "📍 API: http://localhost:8001"
            echo "📚 Docs: http://localhost:8001/docs"
            echo "💚 Health: http://localhost:8001/health"
            echo "🛑 To stop: ./stop.sh"
            echo ""
            echo "📊 View logs: tail -f logs/agentic.log"
        else
            echo "⚠️  Server may still be starting. Check logs: tail -f logs/agentic.log"
        fi
        ;;
    *)
        echo "❌ Invalid choice. Please run again and select 1 or 2."
        exit 1
        ;;
esac
