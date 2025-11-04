#!/bin/bash

# AI Auto-Apply Application Startup Script
# This script starts both backend and frontend servers

set -e  # Exit on error

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}        AI Auto-Apply Application Startup Script            ${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"
echo ""

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
BACKEND_DIR="$SCRIPT_DIR/backend"
FRONTEND_DIR="$SCRIPT_DIR/frontend"

# Function to check if port is in use
check_port() {
    local port=$1
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1 ; then
        return 0  # Port is in use
    else
        return 1  # Port is free
    fi
}

# Function to kill process on port
kill_port() {
    local port=$1
    echo -e "${YELLOW}Checking port $port...${NC}"
    if check_port $port; then
        echo -e "${YELLOW}Port $port is in use. Killing existing process...${NC}"
        lsof -ti:$port | xargs kill -9 2>/dev/null || true
        sleep 2
        echo -e "${GREEN}✓ Port $port is now free${NC}"
    else
        echo -e "${GREEN}✓ Port $port is free${NC}"
    fi
}

# Check if directories exist
if [ ! -d "$BACKEND_DIR" ]; then
    echo -e "${RED}✗ Backend directory not found: $BACKEND_DIR${NC}"
    exit 1
fi

if [ ! -d "$FRONTEND_DIR" ]; then
    echo -e "${RED}✗ Frontend directory not found: $FRONTEND_DIR${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Found backend directory${NC}"
echo -e "${GREEN}✓ Found frontend directory${NC}"
echo ""

# Clean up ports
echo -e "${BLUE}Cleaning up ports...${NC}"
kill_port 8000  # Backend
kill_port 3000  # Frontend default
echo ""

# Start Backend
echo -e "${BLUE}Starting Backend Server...${NC}"
echo -e "${YELLOW}Opening new terminal for backend...${NC}"

osascript <<EOF
tell application "Terminal"
    do script "cd '$BACKEND_DIR' && echo '════════════════════════════════════════' && echo '   Backend Server Starting...' && echo '════════════════════════════════════════' && echo '' && source .venv/bin/activate && python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
    activate
end tell
EOF

echo -e "${GREEN}✓ Backend terminal opened${NC}"
echo -e "   Backend will be available at: ${GREEN}http://localhost:8000${NC}"
echo -e "   API Docs: ${GREEN}http://localhost:8000/docs${NC}"
echo ""

# Wait for backend to start
echo -e "${YELLOW}Waiting for backend to start...${NC}"
sleep 5

# Check if backend is running
if check_port 8000; then
    echo -e "${GREEN}✓ Backend is running on port 8000${NC}"
else
    echo -e "${YELLOW}⚠ Backend may still be starting...${NC}"
fi
echo ""

# Start Frontend
echo -e "${BLUE}Starting Frontend Server...${NC}"
echo -e "${YELLOW}Opening new terminal for frontend...${NC}"

osascript <<EOF
tell application "Terminal"
    do script "cd '$FRONTEND_DIR' && echo '════════════════════════════════════════' && echo '   Frontend Server Starting...' && echo '════════════════════════════════════════' && echo '' && npm start"
    activate
end tell
EOF

echo -e "${GREEN}✓ Frontend terminal opened${NC}"
echo -e "   Frontend will be available at: ${GREEN}http://localhost:3000${NC}"
echo ""

# Wait for frontend to start
echo -e "${YELLOW}Waiting for frontend to start...${NC}"
sleep 8

echo ""
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}        🚀 Application Started Successfully!                ${NC}"
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "📱 Frontend: ${BLUE}http://localhost:3000${NC} (or the port shown in the terminal)"
echo -e "🔧 Backend:  ${BLUE}http://localhost:8000${NC}"
echo -e "📚 API Docs: ${BLUE}http://localhost:8000/docs${NC}"
echo ""
echo -e "${YELLOW}Note: Two new terminal windows have been opened.${NC}"
echo -e "${YELLOW}      - One for the backend server${NC}"
echo -e "${YELLOW}      - One for the frontend server${NC}"
echo ""
echo -e "To stop the servers:"
echo -e "  - Press ${RED}Ctrl+C${NC} in each terminal window"
echo -e "  - Or close the terminal windows"
echo ""
echo -e "${GREEN}Happy coding! 🎉${NC}"
echo ""
