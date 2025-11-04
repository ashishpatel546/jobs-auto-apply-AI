"""Auto-apply API router using CrewAI agents."""
import logging
import uuid
import asyncio
import threading
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, HTTPException, status
from app.models import (
    AutoApplyRequest,
    AutoApplyResponse,
    AutoApplyStatusRequest,
    ApplicationResult,
    ApplicationStatus,
    ApplicationStatusResponse,
    UserProfile,
    JobListing,
)
from app.services import firebase_service
from app.flows.auto_apply_flow import AutoApplyFlow

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["auto-apply"])


def _run_flow_in_thread(request_id: str, user_id: str, max_applications: int):
    """
    Run CrewAI flow in a new thread with its own event loop.
    This ensures true fire-and-forget behavior without blocking the API response.
    """
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # Create and execute the flow
        flow = AutoApplyFlow(request_id, user_id, max_applications)
        loop.run_until_complete(flow.execute())
        
        loop.close()
        logger.info(f"Flow completed for request {request_id}")
    except Exception as e:
        logger.error(f"Error in background thread for request {request_id}: {e}", exc_info=True)


@router.post("/auto-apply", response_model=AutoApplyStatusRequest)
async def trigger_auto_apply(request: AutoApplyRequest):
    """
    Trigger the CrewAI-powered auto-apply process asynchronously.
    
    This endpoint returns immediately with a request_id. The actual processing
    happens in the background using CrewAI agents and can be checked using
    the /auto-apply/status endpoint.
    
    Process Flow:
    1. Job Search Agent finds relevant jobs
    2. Job Matching Agent analyzes fit (>80% threshold)
    3. Application Agent submits applications
    
    Args:
        request: AutoApplyRequest with user_id and max_applications
        
    Returns:
        AutoApplyStatusRequest with request_id to check status later
    """
    request_id = str(uuid.uuid4())
    started_at = datetime.utcnow()
    max_apps = request.max_applications or 10
    
    logger.info(
        f"[AGENTIC] Triggering CrewAI auto-apply for user {request.user_id}, "
        f"request_id: {request_id}, max_apps: {max_apps}"
    )
    
    try:
        # Start background processing in a separate thread with its own event loop
        thread = threading.Thread(
            target=_run_flow_in_thread,
            args=(request_id, request.user_id, max_apps),
            daemon=True
        )
        thread.start()
        
        # Return immediately
        logger.info(f"[AGENTIC] Request {request_id} started in background thread")
        return AutoApplyStatusRequest(
            request_id=request_id,
            user_id=request.user_id,
            status="processing",
            message=f"CrewAI agents are processing your auto-apply request. Check status with request_id.",
            started_at=started_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error triggering auto-apply: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start auto-apply process: {str(e)}"
        )


@router.get("/auto-apply/status/{request_id}", response_model=AutoApplyResponse)
async def get_auto_apply_status(request_id: str):
    """
    Get the status of an auto-apply request.
    
    Args:
        request_id: The unique request identifier
        
    Returns:
        AutoApplyResponse with current status and results
    """
    try:
        status_data = await firebase_service.get_auto_apply_status(request_id)
        
        if not status_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Auto-apply request not found: {request_id}"
            )
        
        return status_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching auto-apply status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch auto-apply status: {str(e)}"
        )


@router.get("/applications/{application_id}", response_model=ApplicationStatusResponse)
async def get_application_status(application_id: str):
    """
    Get the status of a specific application.
    
    Args:
        application_id: The unique application identifier
        
    Returns:
        ApplicationStatusResponse with application details
    """
    try:
        result = await firebase_service.get_application_result(application_id)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Application not found: {application_id}"
            )
        
        return ApplicationStatusResponse(
            application_id=result.application_id,
            status=result.status,
            job_title=result.job_title,
            company=result.company,
            applied_at=result.applied_at,
            details={
                "match_score": result.match_score,
                "error_message": result.error_message,
                "job_id": result.job_id
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching application status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch application status: {str(e)}"
        )


@router.get("/users/{user_id}/applications", response_model=List[ApplicationResult])
async def get_user_applications(user_id: str, limit: int = 50):
    """
    Get all applications for a specific user.
    
    Args:
        user_id: User's unique identifier
        limit: Maximum number of applications to return
        
    Returns:
        List of ApplicationResult objects
    """
    try:
        applications = await firebase_service.get_user_applications(user_id, limit)
        return applications
        
    except Exception as e:
        logger.error(f"Error fetching user applications: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch user applications: {str(e)}"
        )


@router.post("/users/profile", response_model=UserProfile, status_code=status.HTTP_201_CREATED)
async def save_user_profile(profile: UserProfile):
    """
    Save or update user profile and preferences.
    
    Args:
        profile: UserProfile object with user information
        
    Returns:
        Saved UserProfile object
    """
    try:
        await firebase_service.save_user_profile(profile)
        logger.info(f"User profile saved successfully for user: {profile.user_id}")
        return profile
        
    except Exception as e:
        logger.error(f"Error saving user profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save user profile: {str(e)}"
        )


@router.get("/users/{user_id}/profile", response_model=UserProfile)
async def get_user_profile(user_id: str):
    """
    Get user profile and preferences.
    
    Args:
        user_id: User's unique identifier
        
    Returns:
        UserProfile object
    """
    try:
        profile = await firebase_service.get_user_profile(user_id)
        
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User profile not found: {user_id}"
            )
        
        return profile
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching user profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch user profile: {str(e)}"
        )


@router.post("/jobs", response_model=JobListing, status_code=status.HTTP_201_CREATED)
async def create_job(job: JobListing):
    """
    Create a job listing manually (stored in Firestore).
    
    This allows adding jobs via API instead of scraping.
    The job_id will be auto-generated if not provided.
    """
    try:
        import random
        # Generate job_id if not provided
        if not job.job_id:
            job.job_id = f"job_{int(datetime.utcnow().timestamp())}_{random.randint(1000,9999)}"
        
        # Set posted_date if not provided
        if not job.posted_date:
            job.posted_date = datetime.utcnow()
        
        # Save to Firebase
        ok = await firebase_service.save_job_listing(job)
        if not ok:
            raise Exception("Failed to save job to Firebase")
        
        logger.info(f"Job created successfully: {job.job_id} - {job.title} at {job.company}")
        return job
    except Exception as e:
        logger.error(f"Error creating job: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create job: {str(e)}"
        )


@router.get("/jobs", response_model=List[JobListing])
async def list_jobs(keywords: Optional[str] = None, locations: Optional[str] = None, limit: int = 50):
    """List jobs with optional comma-separated keywords and locations."""
    try:
        kw_list = [k.strip() for k in keywords.split(',')] if keywords else None
        loc_list = [l.strip() for l in locations.split(',')] if locations else None
        jobs = await firebase_service.get_jobs(keywords=kw_list, locations=loc_list, limit=limit)
        return jobs
    except Exception as e:
        logger.error(f"Error listing jobs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list jobs: {str(e)}"
        )


@router.get("/users/{user_id}/auto-apply-requests")
async def list_auto_apply_requests(user_id: str, limit: int = 50):
    """Return auto-apply request history for a user."""
    try:
        docs = await firebase_service.get_auto_apply_requests_for_user(user_id, limit=limit)
        return docs
    except Exception as e:
        logger.error(f"Error fetching auto-apply requests: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch auto-apply requests: {str(e)}"
        )
