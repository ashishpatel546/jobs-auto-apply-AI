#!/usr/bin/env python3
"""
Simple test to verify Firebase/Firestore connectivity
"""

import sys
sys.path.insert(0, '/Users/ashishkumar/Desktop/assignment/backend')

from app.services.firebase_service import FirebaseService
from app.models import UserProfile, JobPreferences

async def test_firebase():
    print("="*60)
    print("Testing Firebase/Firestore Connectivity")
    print("="*60)
    
    # Initialize service
    firebase = FirebaseService()
    firebase.initialize()
    
    # Create a test profile
    test_profile = UserProfile(
        user_id="test_firebase_123",
        full_name="Test User",
        email="test@example.com",
        phone="+1-555-0000",
        skills=["Python", "FastAPI"],
        experience_years=5,
        education="BS CS",
        preferences=JobPreferences(
            keywords=["software engineer"],
            locations=["Remote"],
            job_types=["Full-time"],
            experience_levels=["Senior"],
            min_salary=100000
        )
    )
    
    # Save profile
    print("\n1. Saving test profile...")
    saved = await firebase.save_user_profile(test_profile)
    print(f"   Result: {'✓ Saved' if saved else '✗ Failed'}")
    
    # Retrieve profile
    print("\n2. Retrieving test profile...")
    retrieved = await firebase.get_user_profile("test_firebase_123")
    
    if retrieved:
        print(f"   ✓ Retrieved profile:")
        print(f"     - User ID: {retrieved.user_id}")
        print(f"     - Name: {retrieved.full_name}")
        print(f"     - Email: {retrieved.email}")
        print(f"     - Skills: {retrieved.skills}")
    else:
        print(f"   ✗ Failed to retrieve profile")
    
    print("\n" + "="*60)
    return retrieved is not None

if __name__ == "__main__":
    import asyncio
    result = asyncio.run(test_firebase())
    sys.exit(0 if result else 1)
