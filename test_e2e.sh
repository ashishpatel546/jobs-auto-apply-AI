#!/bin/bash

# End-to-End Test Script for AI Auto-Apply Feature (using curl)

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
BOLD='\033[1m'
NC='\033[0m' # No Color

BASE_URL="http://localhost:8000"
API_BASE="$BASE_URL/api/v1"

print_header() {
    echo ""
    echo -e "${BOLD}${YELLOW}============================================================${NC}"
    echo -e "${BOLD}${YELLOW}$1${NC}"
    echo -e "${BOLD}${YELLOW}============================================================${NC}"
    echo ""
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ $1${NC}"
}

# Test 1: Health Check
test_health_check() {
    print_header "TEST 1: Health Check"
    response=$(curl -s "$BASE_URL/health")
    echo "$response" | python3 -m json.tool
    
    if echo "$response" | grep -q '"status":"healthy"'; then
        print_success "Health check passed"
        return 0
    else
        print_error "Health check failed"
        return 1
    fi
}

# Test 2: Root Endpoint
test_root_endpoint() {
    print_header "TEST 2: Root Endpoint"
    response=$(curl -s "$BASE_URL/")
    echo "$response" | python3 -m json.tool
    
    if echo "$response" | grep -q '"status":"running"'; then
        print_success "Root endpoint accessible"
        return 0
    else
        print_error "Root endpoint failed"
        return 1
    fi
}

# Test 3: Save User Profile
test_save_profile() {
    print_header "TEST 3: Save User Profile"
    
    print_info "Saving user profile..."
    
    response=$(curl -s -X POST "$API_BASE/users/profile" \
        -H "Content-Type: application/json" \
        -d '{
            "user_id": "test_user_456",
            "full_name": "Jane Smith",
            "email": "jane.smith@example.com",
            "phone": "+1-555-0123",
            "resume_text": "Senior Software Engineer with 7+ years experience in full-stack development. Expert in Python, JavaScript, React, and cloud architecture. Led teams of 5+ engineers.",
            "target_role": "Lead Software Engineer",
            "skills": ["Python", "JavaScript", "React", "Node.js", "AWS", "Kubernetes", "Docker"],
            "experience_years": 7,
            "education": "BS Computer Science, MIT",
            "location": "New York, NY",
            "preferences": {
                "job_type": "full-time",
                "remote_preference": "hybrid",
                "desired_locations": ["New York", "San Francisco", "Remote"],
                "min_salary": 150000,
                "max_salary": 200000,
                "industry_preferences": ["Technology", "Finance"],
                "company_size_preference": ["startup", "mid-size"]
            }
        }')
    
    echo "$response" | python3 -m json.tool
    
    if echo "$response" | grep -q '"user_id":"test_user_456"'; then
        print_success "User profile saved successfully"
        return 0
    else
        print_error "Failed to save user profile"
        return 1
    fi
}

# Test 4: Auto-Apply Trigger
test_auto_apply() {
    print_header "TEST 4: Auto-Apply Trigger"
    
    print_info "Sending auto-apply request..."
    
    response=$(curl -s -X POST "$API_BASE/auto-apply" \
        -H "Content-Type: application/json" \
        -d '{
            "user_id": "test_user_456",
            "max_applications": 3
        }')
    
    echo "$response" | python3 -m json.tool
    
    # Extract request_id and first application_id
    REQUEST_ID=$(echo "$response" | python3 -c "import sys, json; print(json.load(sys.stdin).get('request_id', ''))" 2>/dev/null)
    APP_ID=$(echo "$response" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('results', [{}])[0].get('application_id', '') if d.get('results') else '')" 2>/dev/null)
    
    if [ -n "$REQUEST_ID" ]; then
        print_success "Auto-apply triggered. Request ID: $REQUEST_ID"
        echo "$REQUEST_ID" > /tmp/auto_apply_request_id.txt
        if [ -n "$APP_ID" ]; then
            echo "$APP_ID" > /tmp/auto_apply_app_id.txt
        fi
        return 0
    else
        print_error "Auto-apply trigger failed"
        return 1
    fi
}

# Test 5: Check Application Status
test_status_check() {
    print_header "TEST 5: Application Status Check"
    
    if [ -f /tmp/auto_apply_app_id.txt ]; then
        APP_ID=$(cat /tmp/auto_apply_app_id.txt)
        print_info "Checking status for application ID: $APP_ID"
        
        response=$(curl -s "$API_BASE/applications/$APP_ID")
        echo "$response" | python3 -m json.tool
        
        if echo "$response" | grep -q '"application_id"'; then
            print_success "Application status retrieved successfully"
            return 0
        else
            print_error "Failed to get application status"
            return 1
        fi
    else
        print_error "No application ID found from previous test"
        return 1
    fi
}

# Test 6: Get User Applications
test_user_applications() {
    print_header "TEST 6: User Applications History"
    
    USER_ID="test_user_456"
    print_info "Fetching applications for user: $USER_ID"
    
    response=$(curl -s "$API_BASE/users/$USER_ID/applications")
    echo "$response" | python3 -m json.tool | head -40
    
    if echo "$response" | grep -q '"application_id"'; then
        count=$(echo "$response" | python3 -c "import sys, json; print(len(json.load(sys.stdin)))" 2>/dev/null)
        print_success "Retrieved $count applications for user"
        return 0
    else
        print_error "Failed to retrieve user applications"
        return 1
    fi
}

# Test 7: API Documentation
test_api_docs() {
    print_header "TEST 7: API Documentation"
    
    print_info "Checking Swagger UI availability..."
    response=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/docs")
    
    if [ "$response" = "200" ]; then
        print_success "API documentation available at: $BASE_URL/docs"
        return 0
    else
        print_error "API documentation not accessible"
        return 1
    fi
}

# Main execution
main() {
    echo -e "${BOLD}${BLUE}"
    echo "╔════════════════════════════════════════════════════════════╗"
    echo "║      AI Auto-Apply End-to-End Test Suite (cURL)           ║"
    echo "╚════════════════════════════════════════════════════════════╝"
    echo -e "${NC}"
    
    PASSED=0
    FAILED=0
    
    # Run all tests
    test_health_check && ((PASSED++)) || ((FAILED++))
    test_root_endpoint && ((PASSED++)) || ((FAILED++))
    test_save_profile && ((PASSED++)) || ((FAILED++))
    test_auto_apply && ((PASSED++)) || ((FAILED++))
    sleep 2  # Wait a bit before checking status
    test_status_check && ((PASSED++)) || ((FAILED++))
    test_user_applications && ((PASSED++)) || ((FAILED++))
    test_api_docs && ((PASSED++)) || ((FAILED++))
    
    true  # Ensure last command succeeds
    
    # Summary
    print_header "TEST SUMMARY"
    TOTAL=$((PASSED + FAILED))
    echo -e "${BOLD}Total: $TOTAL | ${GREEN}Passed: $PASSED${NC}${BOLD} | ${RED}Failed: $FAILED${NC}"
    
    if [ $FAILED -eq 0 ]; then
        echo -e "\n${GREEN}${BOLD}🎉 All tests passed!${NC}"
        exit 0
    else
        echo -e "\n${RED}${BOLD}❌ Some tests failed. Please check the logs above.${NC}"
        exit 1
    fi
}

# Run main function
main
