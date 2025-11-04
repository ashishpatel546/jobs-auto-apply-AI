import logging
import uuid
import random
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
from app.services import firebase_service, ai_service, job_scraper_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["auto-apply"])


def _run_async_in_thread(request_id: str, user_id: str, max_applications: int):
    """
    Wrapper to run async function in a new thread with its own event loop.
    This ensures true fire-and-forget behavior without blocking the API response.
    """
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(_process_auto_apply_background(request_id, user_id, max_applications))
        loop.close()
    except Exception as e:
        logger.error(f"Error in background thread for request {request_id}: {e}", exc_info=True)


async def _process_auto_apply_background(request_id: str, user_id: str, max_applications: int):
    """
    Background task to process auto-apply jobs.
    This runs asynchronously and saves results to Firebase.
    """
    started_at = datetime.utcnow()
    
    logger.info(f"Background processing started for request_id: {request_id}")
    
    try:
        # Save initial "processing" status to Firebase
        # This is done in background so it doesn't block the API response
        initial_status = AutoApplyResponse(
            request_id=request_id,
            user_id=user_id,
            status="processing",
            total_jobs_found=0,
            applications_submitted=0,
            applications_failed=0,
            applications_skipped=0,
            results=[],
            started_at=started_at,
            completed_at=None
        )
        await firebase_service.save_auto_apply_status(request_id, initial_status)
        logger.info(f"Saved initial 'processing' status for request_id: {request_id}")
        
        # 1. Get user profile and preferences
        user_profile = await firebase_service.get_user_profile(user_id)
        if not user_profile:
            error_status = AutoApplyResponse(
                request_id=request_id,
                user_id=user_id,
                status="failed",
                total_jobs_found=0,
                applications_submitted=0,
                applications_failed=0,
                applications_skipped=0,
                results=[],
                started_at=started_at,
                completed_at=datetime.utcnow()
            )
            await firebase_service.save_auto_apply_status(request_id, error_status)
            logger.error(f"User profile not found for user_id: {user_id}")
            return
        
        logger.info(f"Retrieved user profile for {user_profile.full_name}")
        
        # 2. Scrape job listings based on preferences
        jobs = await job_scraper_service.scrape_jobs(
            keywords=user_profile.preferences.keywords,
            locations=user_profile.preferences.locations,
            max_results=max_applications * 2
        )
        
        logger.info(f"Found {len(jobs)} job listings")
        
        # 2.1 Filter out jobs with passed application deadlines
        jobs_before_filter = len(jobs)
        jobs = [job for job in jobs if job.is_application_open()]
        jobs_filtered_count = jobs_before_filter - len(jobs)
        
        if jobs_filtered_count > 0:
            logger.info(f"Filtered out {jobs_filtered_count} jobs with passed application deadlines")
        
        if not jobs:
            completed_status = AutoApplyResponse(
                request_id=request_id,
                user_id=user_id,
                status="completed",
                total_jobs_found=jobs_before_filter,
                applications_submitted=0,
                applications_failed=0,
                applications_skipped=jobs_filtered_count,
                results=[],
                started_at=started_at,
                completed_at=datetime.utcnow()
            )
            await firebase_service.save_auto_apply_status(request_id, completed_status)
            return
        
        # 3. Analyze jobs using AI
        match_scores = await ai_service.batch_analyze_jobs(user_profile, jobs)
        recommended_matches = [m for m in match_scores if m.recommended][:max_applications]
        
        logger.info(f"AI analysis complete: {len(recommended_matches)} recommended jobs")
        
        # 4. Apply to jobs
        results = []
        applications_submitted = 0
        applications_failed = 0
        applications_skipped = len(jobs) - len(recommended_matches)
        
        for match in recommended_matches:
            job = next(j for j in jobs if j.job_id == match.job_id)
            
            try:
                # Generate cover letter
                cover_letter = await ai_service.generate_cover_letter(user_profile, job)
                
                # Submit application (returns success, error_message)
                application_success, error_message = await _submit_application(user_profile, job, cover_letter)
                
                application_id = str(uuid.uuid4())
                
                result = ApplicationResult(
                    application_id=application_id,
                    job_id=job.job_id,
                    user_id=user_id,
                    status=ApplicationStatus.SUCCESS if application_success else ApplicationStatus.FAILED,
                    job_title=job.title,
                    company=job.company,
                    match_score=match.match_score,  # Always include match score
                    applied_at=datetime.utcnow(),
                    error_message=error_message if error_message else None,
                    cover_letter=cover_letter[:200] + "..." if len(cover_letter) > 200 else cover_letter
                )
                
                # Save individual application to Firebase
                await firebase_service.save_application_result(result)
                
                results.append(result)
                
                if application_success:
                    applications_submitted += 1
                else:
                    applications_failed += 1
                
                logger.info(
                    f"Application {application_id} for {job.title} (match: {match.match_score:.2f}): "
                    f"{result.status}" + (f" - {error_message}" if error_message else "")
                )
                
            except Exception as e:
                logger.error(f"Error processing application for job {job.job_id}: {e}")
                applications_failed += 1
                
                error_result = ApplicationResult(
                    application_id=str(uuid.uuid4()),
                    job_id=job.job_id,
                    user_id=user_id,
                    status=ApplicationStatus.FAILED,
                    job_title=job.title,
                    company=job.company,
                    match_score=match.match_score,
                    applied_at=datetime.utcnow(),
                    error_message=str(e)
                )
                results.append(error_result)
        
        # Save final status to Firebase
        completed_at = datetime.utcnow()
        final_status = AutoApplyResponse(
            request_id=request_id,
            user_id=user_id,
            status="completed",
            total_jobs_found=len(jobs),
            applications_submitted=applications_submitted,
            applications_failed=applications_failed,
            applications_skipped=applications_skipped,
            results=results,
            started_at=started_at,
            completed_at=completed_at
        )
        
        await firebase_service.save_auto_apply_status(request_id, final_status)
        
        logger.info(
            f"Auto-apply completed for request_id {request_id}. "
            f"Submitted: {applications_submitted}, Failed: {applications_failed}"
        )
        
    except Exception as e:
        logger.error(f"Error in background auto-apply: {e}", exc_info=True)
        error_status = AutoApplyResponse(
            request_id=request_id,
            user_id=user_id,
            status="failed",
            total_jobs_found=0,
            applications_submitted=0,
            applications_failed=0,
            applications_skipped=0,
            results=[],
            started_at=started_at,
            completed_at=datetime.utcnow()
        )
        await firebase_service.save_auto_apply_status(request_id, error_status)


@router.post("/auto-apply", response_model=AutoApplyStatusRequest)
async def trigger_auto_apply(request: AutoApplyRequest):
    """
    Trigger the AI auto-apply process asynchronously.
    
    This endpoint returns immediately with a request_id. The actual processing
    happens in the background and can be checked using the /auto-apply/status endpoint.
    
    Args:
        request: AutoApplyRequest with user_id and max_applications
        
    Returns:
        AutoApplyStatusRequest with request_id to check status later
    """
    request_id = str(uuid.uuid4())
    started_at = datetime.utcnow()
    max_apps = request.max_applications or 10
    
    logger.info(
        f"Triggering async auto-apply for user {request.user_id}, "
        f"request_id: {request_id}"
    )
    
    try:
        # Start background processing in a separate thread with its own event loop
        # This ensures TRUE fire-and-forget - response returns immediately
        thread = threading.Thread(
            target=_run_async_in_thread,
            args=(request_id, request.user_id, max_apps),
            daemon=True  # Daemon thread won't block application shutdown
        )
        thread.start()
        
        # Return immediately (< 5ms - nothing blocking)
        return AutoApplyStatusRequest(
            request_id=request_id,
            user_id=request.user_id,
            status="processing",
            message=f"Auto-apply process started in background. Check status with request_id.",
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
        request_id: The request_id returned from trigger_auto_apply
        
    Returns:
        AutoApplyResponse with current status and results
    """
    try:
        status_data = await firebase_service.get_auto_apply_status(request_id)
        
        if not status_data:
            # If status not found, it might be a very new request that hasn't been saved yet
            # Return a default "processing" status instead of 404
            logger.info(f"Status not found in Firebase for {request_id}, returning default processing status")
            return AutoApplyResponse(
                request_id=request_id,
                user_id="unknown",
                status="processing",
                total_jobs_found=0,
                applications_submitted=0,
                applications_failed=0,
                applications_skipped=0,
                results=[],
                started_at=datetime.utcnow(),
                completed_at=None
            )
        
        return status_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving auto-apply status: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve status: {str(e)}"
        )


@router.get("/applications/{application_id}", response_model=ApplicationStatusResponse)
async def get_application_status(application_id: str):
    """
    Get the status of a specific job application.
    
    Args:
        application_id: Unique identifier for the application
        
    Returns:
        ApplicationStatusResponse with current status and details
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
    Get application history for a user.
    
    Args:
        user_id: User's unique identifier
        limit: Maximum number of applications to return (default: 50)
        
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


@router.post("/users/profile", response_model=UserProfile)
async def upsert_user_profile(profile: UserProfile):
    """Create or update a user profile."""
    try:
        ok = await firebase_service.save_user_profile(profile)
        if not ok:
            raise Exception("Failed to save profile to Firebase")
        return profile
    except Exception as e:
        logger.error(f"Error saving user profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save user profile: {str(e)}"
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


async def _submit_application(
    user_profile: UserProfile, job: JobListing, cover_letter: str
) -> tuple[bool, str]:
    """
    Simulate submitting a job application.
    
    In production, this would integrate with job board APIs or use browser
    automation to submit applications.
    
    Args:
        user_profile: User's profile
        job: Job listing to apply to
        cover_letter: Generated cover letter
        
    Returns:
        Tuple of (success: bool, error_message: str or empty string)
    """
    # Simulate various success/failure scenarios
    import random
    
    rand_val = random.random()
    
    if rand_val < 0.85:  # 85% success rate
        logger.info(
            f"✓ Application submitted: {user_profile.full_name} → {job.title} at {job.company}"
        )
        return True, ""
    elif rand_val < 0.90:  # 5% - Application portal error
        error = "Job application portal is temporarily unavailable"
        logger.warning(f"✗ Application failed: {error}")
        return False, error
    elif rand_val < 0.95:  # 5% - Position filled
        error = "Position has already been filled"
        logger.warning(f"✗ Application failed: {error}")
        return False, error
    else:  # 5% - Application deadline passed
        error = "Application deadline has passed"
        logger.warning(f"✗ Application failed: {error}")
        return False, error
