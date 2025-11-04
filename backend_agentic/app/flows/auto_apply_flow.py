"""Auto-Apply Flow - Orchestrates the job search, matching, and application process."""
import logging
import json
import uuid
from datetime import datetime
from typing import Dict, List, Any
from crewai import Crew, Task, Process
from app.agents.job_search_agent import create_job_search_agent, get_job_search_task_description
from app.agents.job_matching_agent import create_job_matching_agent, get_job_matching_task_description
from app.agents.application_agent import create_application_agent, get_application_task_description
from app.services.firebase_service import firebase_service
from app.models import AutoApplyResponse, ApplicationResult, ApplicationStatus

logger = logging.getLogger(__name__)


class AutoApplyFlow:
    """
    CrewAI Flow for automated job application process.
    
    This flow orchestrates three specialized agents:
    1. Job Search Agent - Finds relevant jobs
    2. Job Matching Agent - Analyzes fit (>80% threshold)
    3. Application Agent - Submits applications
    """
    
    def __init__(self, request_id: str, user_id: str, max_applications: int = 10):
        """
        Initialize the Auto-Apply Flow.
        
        Args:
            request_id: Unique identifier for this auto-apply request
            user_id: User identifier
            max_applications: Maximum number of applications to submit
        """
        self.request_id = request_id
        self.user_id = user_id
        self.max_applications = max_applications
        self.started_at = datetime.utcnow()
        
        logger.info(f"Initialized AutoApplyFlow {request_id} for user {user_id}")
    
    async def execute(self) -> AutoApplyResponse:
        """
        Execute the full auto-apply flow.
        
        Returns:
            AutoApplyResponse with complete results
        """
        try:
            # Update status to processing
            await self._update_status("processing", 0, 0, 0, 0, [])
            
            # Step 1: Get user profile
            logger.info(f"[{self.request_id}] Step 1: Retrieving user profile")
            user_profile = await firebase_service.get_user_profile(self.user_id)
            
            if not user_profile:
                logger.error(f"User profile not found for {self.user_id}")
                return await self._create_error_response("User profile not found")
            
            logger.info(f"Retrieved profile for {user_profile.full_name}")
            user_profile_dict = user_profile.model_dump(mode='json')
            
            # Step 2: Job Search Crew - Find relevant jobs
            logger.info(f"[{self.request_id}] Step 2: Executing Job Search Crew")
            jobs_data = await self._execute_job_search_crew(user_profile_dict)
            
            if not jobs_data:
                logger.warning("No jobs found")
                return await self._create_completed_response(
                    total_found=0,
                    submitted=0,
                    failed=0,
                    skipped=0,
                    results=[]
                )
            
            logger.info(f"Found {len(jobs_data)} jobs")
            
            # Step 3: Job Matching Crew - Analyze fit and filter (>80%)
            logger.info(f"[{self.request_id}] Step 3: Executing Job Matching Crew")
            recommended_jobs = await self._execute_job_matching_crew(
                user_profile_dict,
                jobs_data
            )
            
            if not recommended_jobs:
                logger.warning("No jobs met the 80% match threshold")
                return await self._create_completed_response(
                    total_found=len(jobs_data),
                    submitted=0,
                    failed=0,
                    skipped=len(jobs_data),
                    results=[]
                )
            
            logger.info(f"{len(recommended_jobs)} jobs meet the 80% threshold")
            
            # Step 4: Application Crew - Submit applications
            logger.info(f"[{self.request_id}] Step 4: Executing Application Crew")
            application_results = await self._execute_application_crew(
                user_profile_dict,
                recommended_jobs
            )
            
            # Calculate statistics
            submitted = sum(1 for r in application_results if r.status == ApplicationStatus.SUCCESS)
            failed = sum(1 for r in application_results if r.status == ApplicationStatus.FAILED)
            skipped = len(jobs_data) - len(recommended_jobs)
            
            logger.info(
                f"[{self.request_id}] Completed: "
                f"{submitted} submitted, {failed} failed, {skipped} skipped"
            )
            
            # Return final response
            return await self._create_completed_response(
                total_found=len(jobs_data),
                submitted=submitted,
                failed=failed,
                skipped=skipped,
                results=application_results
            )
        
        except Exception as e:
            logger.error(f"Error in auto-apply flow: {e}", exc_info=True)
            return await self._create_error_response(str(e))
    
    async def _execute_job_search_crew(self, user_profile_dict: dict) -> List[dict]:
        """Execute the job search crew to find relevant jobs."""
        try:
            # Create agent
            job_search_agent = create_job_search_agent()
            
            # Create task
            task = Task(
                description=get_job_search_task_description(
                    self.user_id,
                    self.max_applications
                ),
                agent=job_search_agent,
                expected_output="A JSON object with 'jobs' array and 'count' number"
            )
            
            # Create and run crew
            crew = Crew(
                agents=[job_search_agent],
                tasks=[task],
                process=Process.sequential,
                verbose=True
            )
            
            result = crew.kickoff()
            logger.info(f"Job search crew result type: {type(result)}, value: {str(result)[:200]}")
            
            # Parse result
            jobs = []
            if isinstance(result, str):
                try:
                    parsed = json.loads(result)
                    if isinstance(parsed, dict) and "jobs" in parsed:
                        jobs = parsed["jobs"]
                    elif isinstance(parsed, list):
                        jobs = parsed
                except json.JSONDecodeError:
                    logger.warning(f"Could not parse job search result as JSON: {result[:200]}")
            elif isinstance(result, dict):
                if "jobs" in result:
                    jobs = result["jobs"]
            elif isinstance(result, list):
                jobs = result
            
            # Fallback: If agent returned empty, search directly
            if not jobs:
                logger.warning("Agent returned no jobs, attempting direct Firebase search as fallback")
                preferences = user_profile_dict.get("preferences", {})
                keywords = preferences.get("keywords", ["software engineer"])
                locations = preferences.get("locations", None)
                
                # Direct Firebase search
                jobs_from_db = await firebase_service.get_jobs(
                    keywords=keywords,
                    locations=locations,
                    limit=self.max_applications * 3
                )
                
                # Filter valid jobs
                valid_jobs = [job for job in jobs_from_db if job.is_application_open()]
                jobs = [job.model_dump(mode='json') for job in valid_jobs]
                logger.info(f"Fallback search found {len(jobs)} jobs")
            
            return jobs
        
        except Exception as e:
            logger.error(f"Error in job search crew: {e}", exc_info=True)
            return []
    
    async def _execute_job_matching_crew(
        self,
        user_profile_dict: dict,
        jobs_data: List[dict]
    ) -> List[dict]:
        """Execute the job matching crew to analyze and filter jobs."""
        try:
            # Create agent
            job_matching_agent = create_job_matching_agent()
            
            # Create task
            task = Task(
                description=get_job_matching_task_description(
                    user_profile_dict,
                    jobs_data,
                    self.max_applications
                ),
                agent=job_matching_agent,
                expected_output="A JSON list of recommended jobs (fit score >= 80%) with matching analysis"
            )
            
            # Create and run crew
            crew = Crew(
                agents=[job_matching_agent],
                tasks=[task],
                process=Process.sequential,
                verbose=True
            )
            
            result = crew.kickoff()
            
            # Parse result
            if isinstance(result, str):
                try:
                    parsed = json.loads(result)
                    if isinstance(parsed, dict) and "recommended_jobs" in parsed:
                        return parsed["recommended_jobs"]
                    elif isinstance(parsed, list):
                        return parsed
                except json.JSONDecodeError:
                    logger.warning("Could not parse matching result as JSON")
            
            return []
        
        except Exception as e:
            logger.error(f"Error in job matching crew: {e}", exc_info=True)
            return []
    
    async def _execute_application_crew(
        self,
        user_profile_dict: dict,
        recommended_jobs: List[dict]
    ) -> List[ApplicationResult]:
        """Execute the application crew to submit applications."""
        try:
            # Create agent
            application_agent = create_application_agent()
            
            # Create task
            task = Task(
                description=get_application_task_description(
                    user_profile_dict,
                    recommended_jobs
                ),
                agent=application_agent,
                expected_output="A JSON summary of application submissions with results and statistics"
            )
            
            # Create and run crew
            crew = Crew(
                agents=[application_agent],
                tasks=[task],
                process=Process.sequential,
                verbose=True
            )
            
            result = crew.kickoff()
            
            # Parse result and create ApplicationResult objects
            results = []
            if isinstance(result, str):
                try:
                    parsed = json.loads(result)
                    if isinstance(parsed, dict) and "applications" in parsed:
                        applications = parsed["applications"]
                    elif isinstance(parsed, list):
                        applications = parsed
                    else:
                        applications = []
                    
                    for app in applications:
                        if isinstance(app, dict):
                            # Ensure required fields exist
                            app_result = ApplicationResult(
                                application_id=app.get("application_id", str(uuid.uuid4())),
                                job_id=app.get("job_id", ""),
                                user_id=self.user_id,
                                status=ApplicationStatus(app.get("status", "failed")),
                                job_title=app.get("job_title", ""),
                                company=app.get("company", ""),
                                match_score=app.get("match_score"),
                                applied_at=datetime.utcnow(),
                                error_message=app.get("error_message"),
                                cover_letter=app.get("cover_letter", "")[:200]
                            )
                            results.append(app_result)
                            
                            # Save to Firebase
                            await firebase_service.save_application_result(app_result)
                
                except json.JSONDecodeError:
                    logger.warning("Could not parse application result as JSON")
            
            return results
        
        except Exception as e:
            logger.error(f"Error in application crew: {e}", exc_info=True)
            return []
    
    async def _update_status(
        self,
        status: str,
        total_found: int,
        submitted: int,
        failed: int,
        skipped: int,
        results: List[ApplicationResult]
    ) -> None:
        """Update the auto-apply status in Firebase."""
        response = AutoApplyResponse(
            request_id=self.request_id,
            user_id=self.user_id,
            status=status,
            total_jobs_found=total_found,
            applications_submitted=submitted,
            applications_failed=failed,
            applications_skipped=skipped,
            results=results,
            started_at=self.started_at,
            completed_at=None if status == "processing" else datetime.utcnow()
        )
        await firebase_service.save_auto_apply_status(self.request_id, response)
    
    async def _create_completed_response(
        self,
        total_found: int,
        submitted: int,
        failed: int,
        skipped: int,
        results: List[ApplicationResult]
    ) -> AutoApplyResponse:
        """Create a completed response and save to Firebase."""
        response = AutoApplyResponse(
            request_id=self.request_id,
            user_id=self.user_id,
            status="completed",
            total_jobs_found=total_found,
            applications_submitted=submitted,
            applications_failed=failed,
            applications_skipped=skipped,
            results=results,
            started_at=self.started_at,
            completed_at=datetime.utcnow()
        )
        await firebase_service.save_auto_apply_status(self.request_id, response)
        return response
    
    async def _create_error_response(self, error_message: str) -> AutoApplyResponse:
        """Create an error response and save to Firebase."""
        response = AutoApplyResponse(
            request_id=self.request_id,
            user_id=self.user_id,
            status="failed",
            total_jobs_found=0,
            applications_submitted=0,
            applications_failed=0,
            applications_skipped=0,
            results=[],
            started_at=self.started_at,
            completed_at=datetime.utcnow()
        )
        await firebase_service.save_auto_apply_status(self.request_id, response)
        logger.error(f"Flow failed: {error_message}")
        return response
