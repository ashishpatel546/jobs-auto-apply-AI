"""Firebase tools for CrewAI agents."""
import logging
from typing import List, Optional
from crewai.tools import tool
from app.services.firebase_service import firebase_service
from app.models import JobListing, UserProfile, ApplicationResult

logger = logging.getLogger(__name__)


@tool("Search Firebase Jobs")
def search_firebase_jobs(keywords: List[str], locations: Optional[List[str]] = None, limit: int = 50) -> str:
    """
    Search for jobs in Firebase based on keywords and locations.
    
    Args:
        keywords: List of keywords to search for (e.g., ["software engineer", "python"])
        locations: Optional list of locations to filter by
        limit: Maximum number of jobs to return
    
    Returns:
        JSON string containing list of matching jobs
    """
    try:
        import asyncio
        import json
        
        # Run async function in sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        jobs = loop.run_until_complete(
            firebase_service.get_jobs(keywords=keywords, locations=locations, limit=limit)
        )
        loop.close()
        
        # Filter out jobs with passed deadlines
        valid_jobs = [job for job in jobs if job.is_application_open()]
        
        # Convert to dict for JSON serialization
        jobs_data = [job.model_dump(mode='json') for job in valid_jobs]
        
        logger.info(f"Found {len(jobs_data)} valid jobs matching keywords: {keywords}")
        return json.dumps({"jobs": jobs_data, "count": len(jobs_data)}, default=str)
    
    except Exception as e:
        logger.error(f"Error searching Firebase jobs: {e}")
        return json.dumps({"error": str(e), "jobs": [], "count": 0})


@tool("Get User Profile")
def get_user_profile(user_id: str) -> str:
    """
    Retrieve user profile from Firebase.
    
    Args:
        user_id: The unique identifier of the user
    
    Returns:
        JSON string containing user profile data including skills, experience, preferences
    """
    try:
        import asyncio
        import json
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        profile = loop.run_until_complete(firebase_service.get_user_profile(user_id))
        loop.close()
        
        if profile:
            profile_data = profile.model_dump(mode='json')
            logger.info(f"Retrieved profile for user {user_id}")
            return json.dumps(profile_data, default=str)
        else:
            return json.dumps({"error": "User profile not found"})
    
    except Exception as e:
        logger.error(f"Error retrieving user profile: {e}")
        return json.dumps({"error": str(e)})


@tool("Save Application Result")
def save_application_result(application_data: dict) -> str:
    """
    Save an application result to Firebase.
    
    Args:
        application_data: Dictionary containing application result data
    
    Returns:
        JSON string with success status
    """
    try:
        import asyncio
        import json
        
        # Convert dict to ApplicationResult model
        result = ApplicationResult(**application_data)
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        success = loop.run_until_complete(firebase_service.save_application_result(result))
        loop.close()
        
        if success:
            logger.info(f"Saved application result {result.application_id}")
            return json.dumps({"success": True, "application_id": result.application_id})
        else:
            return json.dumps({"success": False, "error": "Failed to save application"})
    
    except Exception as e:
        logger.error(f"Error saving application result: {e}")
        return json.dumps({"success": False, "error": str(e)})
