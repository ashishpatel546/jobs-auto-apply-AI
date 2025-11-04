#!/usr/bin/env python3
"""
End-to-End Test Script for AI Auto-Apply Feature
Tests all API endpoints and simulates the complete auto-apply flow
"""

import requests
import json
import time
from typing import Dict, Any

# Configuration
BASE_URL = "http://localhost:8000"
API_BASE = f"{BASE_URL}/api/v1"

# Colors for terminal output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_success(message: str):
    print(f"{Colors.GREEN}✓ {message}{Colors.END}")

def print_error(message: str):
    print(f"{Colors.RED}✗ {message}{Colors.END}")

def print_info(message: str):
    print(f"{Colors.BLUE}ℹ {message}{Colors.END}")

def print_header(message: str):
    print(f"\n{Colors.BOLD}{Colors.YELLOW}{'='*60}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.YELLOW}{message}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.YELLOW}{'='*60}{Colors.END}\n")

def test_health_check() -> bool:
    """Test the health check endpoint"""
    print_header("TEST 1: Health Check")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        response.raise_for_status()
        data = response.json()
        
        print_info(f"Response: {json.dumps(data, indent=2)}")
        
        if data.get("status") == "healthy":
            print_success("Health check passed")
            return True
        else:
            print_error("Health check failed - status not healthy")
            return False
    except Exception as e:
        print_error(f"Health check failed: {str(e)}")
        return False

def test_root_endpoint() -> bool:
    """Test the root endpoint"""
    print_header("TEST 2: Root Endpoint")
    try:
        response = requests.get(BASE_URL, timeout=5)
        response.raise_for_status()
        data = response.json()
        
        print_info(f"Response: {json.dumps(data, indent=2)}")
        
        if data.get("status") == "running":
            print_success("Root endpoint accessible")
            return True
        else:
            print_error("Root endpoint failed")
            return False
    except Exception as e:
        print_error(f"Root endpoint failed: {str(e)}")
        return False

def test_auto_apply_trigger() -> tuple[bool, str]:
    """Test the auto-apply trigger endpoint"""
    print_header("TEST 3: Auto-Apply Trigger")
    
    # Sample user profile
    user_profile = {
        "user_id": "test_user_123",
        "name": "John Doe",
        "email": "john.doe@example.com",
        "resume_text": "Experienced Software Engineer with 5 years in Python, FastAPI, React, and cloud technologies. Built scalable microservices and ML pipelines.",
        "target_role": "Senior Software Engineer",
        "skills": ["Python", "FastAPI", "React", "AWS", "Docker", "Machine Learning"],
        "experience_years": 5,
        "preferences": {
            "job_type": "full-time",
            "remote": True,
            "locations": ["San Francisco", "Remote"],
            "min_salary": 120000
        }
    }
    
    try:
        print_info("Sending auto-apply request...")
        print_info(f"User Profile:\n{json.dumps(user_profile, indent=2)}")
        
        response = requests.post(
            f"{API_BASE}/auto-apply",
            json=user_profile,
            timeout=30
        )
        response.raise_for_status()
        data = response.json()
        
        print_info(f"Response: {json.dumps(data, indent=2)}")
        
        if data.get("status") == "processing":
            request_id = data.get("request_id")
            print_success(f"Auto-apply triggered successfully. Request ID: {request_id}")
            return True, request_id
        else:
            print_error("Auto-apply trigger failed")
            return False, ""
    except Exception as e:
        print_error(f"Auto-apply trigger failed: {str(e)}")
        return False, ""

def test_application_status(request_id: str) -> bool:
    """Test the application status endpoint"""
    print_header("TEST 4: Application Status Check")
    
    try:
        print_info(f"Checking status for request_id: {request_id}")
        
        # Poll status a few times
        for i in range(3):
            response = requests.get(
                f"{API_BASE}/auto-apply/status/{request_id}",
                timeout=5
            )
            response.raise_for_status()
            data = response.json()
            
            print_info(f"Attempt {i+1}: {json.dumps(data, indent=2)}")
            
            if data.get("status") == "completed":
                print_success("Application processing completed")
                return True
            
            time.sleep(2)
        
        print_success("Status endpoint accessible (processing may take time)")
        return True
    except Exception as e:
        print_error(f"Status check failed: {str(e)}")
        return False

def test_user_applications(user_id: str) -> bool:
    """Test the user applications history endpoint"""
    print_header("TEST 5: User Applications History")
    
    try:
        print_info(f"Fetching applications for user_id: {user_id}")
        
        response = requests.get(
            f"{API_BASE}/auto-apply/applications/{user_id}",
            timeout=5
        )
        response.raise_for_status()
        data = response.json()
        
        print_info(f"Response: {json.dumps(data, indent=2)}")
        
        applications = data.get("applications", [])
        print_success(f"Retrieved {len(applications)} applications")
        
        if applications:
            print_info(f"Sample application: {json.dumps(applications[0], indent=2)}")
        
        return True
    except Exception as e:
        print_error(f"User applications fetch failed: {str(e)}")
        return False

def test_cors_headers() -> bool:
    """Test CORS headers"""
    print_header("TEST 6: CORS Headers")
    
    try:
        response = requests.options(
            f"{API_BASE}/auto-apply",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
            },
            timeout=5
        )
        
        cors_header = response.headers.get("Access-Control-Allow-Origin")
        
        if cors_header:
            print_info(f"CORS Header: {cors_header}")
            print_success("CORS headers present")
            return True
        else:
            print_error("CORS headers missing")
            return False
    except Exception as e:
        print_error(f"CORS test failed: {str(e)}")
        return False

def run_all_tests():
    """Run all tests"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}")
    print("╔════════════════════════════════════════════════════════════╗")
    print("║      AI Auto-Apply End-to-End Test Suite                  ║")
    print("╚════════════════════════════════════════════════════════════╝")
    print(Colors.END)
    
    results = {}
    request_id = ""
    user_id = "test_user_123"
    
    # Test 1: Health Check
    results["health_check"] = test_health_check()
    
    # Test 2: Root Endpoint
    results["root_endpoint"] = test_root_endpoint()
    
    # Test 3: Auto-Apply Trigger
    success, request_id = test_auto_apply_trigger()
    results["auto_apply_trigger"] = success
    
    # Test 4: Application Status (only if trigger succeeded)
    if request_id:
        results["application_status"] = test_application_status(request_id)
    else:
        results["application_status"] = False
    
    # Test 5: User Applications
    results["user_applications"] = test_user_applications(user_id)
    
    # Test 6: CORS Headers
    results["cors_headers"] = test_cors_headers()
    
    # Summary
    print_header("TEST SUMMARY")
    
    total_tests = len(results)
    passed_tests = sum(1 for result in results.values() if result)
    failed_tests = total_tests - passed_tests
    
    for test_name, result in results.items():
        status = f"{Colors.GREEN}PASSED{Colors.END}" if result else f"{Colors.RED}FAILED{Colors.END}"
        print(f"  {test_name.replace('_', ' ').title()}: {status}")
    
    print(f"\n{Colors.BOLD}Total: {total_tests} | Passed: {Colors.GREEN}{passed_tests}{Colors.END}{Colors.BOLD} | Failed: {Colors.RED}{failed_tests}{Colors.END}{Colors.BOLD}{Colors.END}")
    
    if failed_tests == 0:
        print(f"\n{Colors.GREEN}{Colors.BOLD}🎉 All tests passed!{Colors.END}")
        return 0
    else:
        print(f"\n{Colors.RED}{Colors.BOLD}❌ Some tests failed. Please check the logs above.{Colors.END}")
        return 1

if __name__ == "__main__":
    try:
        exit_code = run_all_tests()
        exit(exit_code)
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Tests interrupted by user{Colors.END}")
        exit(1)
    except Exception as e:
        print(f"\n{Colors.RED}Unexpected error: {str(e)}{Colors.END}")
        exit(1)
