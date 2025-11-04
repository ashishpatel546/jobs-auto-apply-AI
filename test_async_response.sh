#!/bin/bash

# Test script to verify async auto-apply returns immediately

echo "=========================================="
echo "Testing Async Auto-Apply Response Time"
echo "=========================================="
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

BASE_URL="http://localhost:8000"

echo -e "${BLUE}Step 1: Triggering auto-apply and measuring response time...${NC}"
echo ""

# Measure response time
START_TIME=$(date +%s.%N)

RESPONSE=$(curl -s -w "\n%{http_code}\n%{time_total}" -X POST \
  "${BASE_URL}/api/v1/auto-apply" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test_user_123",
    "max_applications": 10
  }')

END_TIME=$(date +%s.%N)

# Extract HTTP code and time
HTTP_CODE=$(echo "$RESPONSE" | tail -n 1)
RESPONSE_TIME=$(echo "$RESPONSE" | tail -n 2 | head -n 1)
BODY=$(echo "$RESPONSE" | head -n -2)

echo "Response Body:"
echo "$BODY" | jq '.' 2>/dev/null || echo "$BODY"
echo ""
echo -e "HTTP Status Code: ${GREEN}${HTTP_CODE}${NC}"
echo -e "Response Time: ${GREEN}${RESPONSE_TIME} seconds${NC}"
echo ""

# Check if response time is under 1 second
RESPONSE_MS=$(echo "$RESPONSE_TIME * 1000" | bc)
RESPONSE_MS_INT=${RESPONSE_MS%.*}

if [ "$RESPONSE_MS_INT" -lt 1000 ]; then
    echo -e "${GREEN}✓ PASS: Response time is under 1 second (${RESPONSE_MS_INT}ms)${NC}"
    echo -e "${GREEN}✓ Async processing is working correctly!${NC}"
else
    echo -e "${RED}✗ FAIL: Response time is ${RESPONSE_MS_INT}ms (should be < 1000ms)${NC}"
    echo -e "${RED}✗ The endpoint is still processing synchronously${NC}"
fi

echo ""

# Extract request_id from response
REQUEST_ID=$(echo "$BODY" | jq -r '.request_id' 2>/dev/null)

if [ "$REQUEST_ID" != "null" ] && [ ! -z "$REQUEST_ID" ]; then
    echo -e "${BLUE}Step 2: Checking status with request_id: ${REQUEST_ID}${NC}"
    echo ""
    
    # Poll status 5 times
    for i in {1..5}; do
        echo -e "${BLUE}Poll #${i}:${NC}"
        
        STATUS_RESPONSE=$(curl -s "${BASE_URL}/api/v1/auto-apply/status/${REQUEST_ID}")
        
        echo "$STATUS_RESPONSE" | jq '{
            status: .status,
            total_jobs_found: .total_jobs_found,
            applications_submitted: .applications_submitted,
            applications_failed: .applications_failed,
            completed: .completed_at
        }' 2>/dev/null || echo "$STATUS_RESPONSE"
        
        STATUS=$(echo "$STATUS_RESPONSE" | jq -r '.status' 2>/dev/null)
        
        if [ "$STATUS" = "completed" ] || [ "$STATUS" = "failed" ]; then
            echo ""
            echo -e "${GREEN}✓ Processing completed!${NC}"
            echo ""
            echo "Final Results:"
            echo "$STATUS_RESPONSE" | jq '{
                total_jobs_found: .total_jobs_found,
                applications_submitted: .applications_submitted,
                applications_failed: .applications_failed,
                applications_skipped: .applications_skipped,
                results: [.results[] | {
                    job_title: .job_title,
                    company: .company,
                    status: .status,
                    match_score: .match_score,
                    error_message: .error_message
                }]
            }' 2>/dev/null
            break
        fi
        
        echo ""
        
        if [ $i -lt 5 ]; then
            echo "Waiting 3 seconds before next poll..."
            sleep 3
        fi
    done
else
    echo -e "${RED}✗ Could not extract request_id from response${NC}"
fi

echo ""
echo "=========================================="
echo "Test Complete"
echo "=========================================="
