from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class ApplicationStatus(str, Enum):
    """Status of a job application."""
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


class JobPreferences(BaseModel):
    """User preferences for job search and auto-apply."""
    keywords: List[str] = Field(default=["software engineer", "backend developer"])
    locations: List[str] = Field(default=["Remote", "San Francisco", "New York"])
    job_types: List[str] = Field(default=["Full-time", "Contract"])
    experience_levels: List[str] = Field(default=["Mid-Level", "Senior"])
    min_salary: Optional[int] = Field(default=None, description="Minimum salary expectation")
    max_applications_per_day: int = Field(default=10, ge=1, le=50)


class UserProfile(BaseModel):
    """User profile information for job matching."""
    user_id: str
    full_name: str
    email: str
    phone: Optional[str] = None
    resume_url: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    experience_years: int = 0
    education: Optional[str] = None
    preferences: JobPreferences = Field(default_factory=JobPreferences)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class JobListing(BaseModel):
    """Job listing information."""
    job_id: Optional[str] = None
    title: str
    company: str
    location: str
    job_type: str
    description: str
    requirements: List[str] = Field(default_factory=list)
    salary_range: Optional[str] = None
    posted_date: Optional[datetime] = None
    application_deadline: Optional[datetime] = Field(
        default=None, 
        description="Last date to apply for this job"
    )
    application_url: str
    source: str = "manual"
    
    def is_application_open(self) -> bool:
        """Check if the application deadline has not passed."""
        if self.application_deadline is None:
            return True  # No deadline means always open
        
        # Handle both timezone-aware and naive datetimes
        now = datetime.utcnow()
        deadline = self.application_deadline
        
        # Make both timezone-aware for comparison if needed
        if deadline.tzinfo is not None and now.tzinfo is None:
            from datetime import timezone
            now = now.replace(tzinfo=timezone.utc)
        elif deadline.tzinfo is None and now.tzinfo is not None:
            deadline = deadline.replace(tzinfo=None)
            
        return now < deadline


class JobMatchScore(BaseModel):
    """AI-generated match score for a job."""
    job_id: str
    match_score: float = Field(ge=0.0, le=1.0, description="Match score between 0 and 1")
    matching_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    reasoning: str
    recommended: bool


class ApplicationResult(BaseModel):
    """Result of a job application attempt."""
    application_id: str
    job_id: str
    user_id: str
    status: ApplicationStatus
    job_title: str
    company: str
    match_score: Optional[float] = None
    applied_at: datetime = Field(default_factory=datetime.utcnow)
    error_message: Optional[str] = None
    cover_letter: Optional[str] = None


class AutoApplyRequest(BaseModel):
    """Request to trigger auto-apply process."""
    user_id: str
    max_applications: Optional[int] = Field(default=10, ge=1, le=50)


class AutoApplyResponse(BaseModel):
    """Response from auto-apply process."""
    request_id: str
    user_id: str
    status: str
    total_jobs_found: int
    applications_submitted: int
    applications_failed: int
    applications_skipped: int
    results: List[ApplicationResult] = Field(default_factory=list)
    started_at: datetime
    completed_at: Optional[datetime] = None


class AutoApplyStatusRequest(BaseModel):
    """Immediate response when triggering async auto-apply."""
    request_id: str
    user_id: str
    status: str = "processing"
    message: str = "Auto-apply process started. Check status with request_id."
    started_at: datetime


class ApplicationStatusResponse(BaseModel):
    """Response for application status check."""
    application_id: str
    status: ApplicationStatus
    job_title: str
    company: str
    applied_at: datetime
    details: Optional[Dict[str, Any]] = None


class HealthCheckResponse(BaseModel):
    """Health check response."""
    status: str
    timestamp: datetime
    version: str = "0.1.0"
    services: Dict[str, str] = Field(default_factory=dict)
