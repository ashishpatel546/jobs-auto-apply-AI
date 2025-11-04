#!/bin/bash

# AI Auto-Apply Application Stop Script
# This script stops both backend and frontend servers

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${YELLOW}════════════════════════════════════════════════════════════${NC}"
echo -e "${YELLOW}     Stopping AI Auto-Apply Application Servers            ${NC}"
echo -e "${YELLOW}════════════════════════════════════════════════════════════${NC}"
echo ""

# Function to kill process on port
kill_port() {
    local port=$1
    local name=$2
    echo -e "${YELLOW}Checking $name on port $port...${NC}"
    
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1 ; then
        echo -e "${YELLOW}Stopping $name...${NC}"
        lsof -ti:$port | xargs kill -9 2>/dev/null || true
        sleep 1
        
        # Verify it's stopped
        if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1 ; then
            echo -e "${RED}✗ Failed to stop $name${NC}"
        else
            echo -e "${GREEN}✓ $name stopped successfully${NC}"
        fi
    else
        echo -e "${GREEN}✓ $name is not running${NC}"
    fi
}

# Stop Backend (port 8000)
kill_port 8000 "Backend Server"
echo ""

# Stop Frontend (common ports)
kill_port 3000 "Frontend Server (port 3000)"
kill_port 3001 "Frontend Server (port 3001)"
kill_port 61888 "Frontend Server (port 61888)"

echo ""
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}        All servers stopped successfully! ✓                 ${NC}"
echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "${YELLOW}Note: Terminal windows with servers remain open.${NC}"
echo -e "${YELLOW}You can manually close them or press Ctrl+C in each terminal.${NC}"
echo ""
