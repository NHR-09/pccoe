#!/usr/bin/env python3
"""
Test script to verify the Code Architecture Analyzer API is working.
"""

import requests
import json
import time
import sys

BASE_URL = "http://localhost:5000"

def test_api_health():
    """Test if API is responding"""
    try:
        response = requests.get(f"{BASE_URL}/api/test", timeout=5)
        if response.status_code == 200:
            print("✓ API health check passed")
            return True
        else:
            print(f"✗ API health check failed: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"✗ API not reachable: {e}")
        return False

def test_analyze_endpoint():
    """Test the analyze endpoint with a small repo"""
    print("Testing analyze endpoint...")
    
    test_data = {
        "repo_url": "https://github.com/octocat/Hello-World.git",
        "branch": "master"
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/analyze",
            json=test_data,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            job_id = result.get("job_id")
            print(f"✓ Analysis started, job ID: {job_id}")
            return job_id
        else:
            print(f"✗ Analyze endpoint failed: {response.status_code}")
            print(f"Response: {response.text}")
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"✗ Analyze request failed: {e}")
        return None

def test_job_status(job_id):
    """Test job status endpoint"""
    if not job_id:
        return False
        
    print(f"Testing job status for {job_id}...")
    
    try:
        response = requests.get(f"{BASE_URL}/api/jobs/{job_id}/status", timeout=5)
        
        if response.status_code == 200:
            status = response.json()
            print(f"✓ Job status: {status.get('status')} ({status.get('progress', 0)}%)")
            return True
        else:
            print(f"✗ Job status failed: {response.status_code}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"✗ Job status request failed: {e}")
        return False

def main():
    print("🧪 Testing Code Architecture Analyzer API")
    print("=" * 45)
    
    # Test API health
    if not test_api_health():
        print("\n❌ API server is not running or not responding")
        print("Please start the server with: python api_server.py")
        return 1
    
    # Test analyze endpoint
    job_id = test_analyze_endpoint()
    
    # Test job status
    if job_id:
        time.sleep(2)  # Wait a bit
        test_job_status(job_id)
    
    print("\n✅ Basic API tests completed")
    print("🌐 Open http://localhost:5000/ui to test the full UI")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())