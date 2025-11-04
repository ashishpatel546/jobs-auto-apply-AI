import os
import logging
from typing import Optional, List
import firebase_admin
from firebase_admin import credentials, firestore, db
from datetime import datetime
from app.config import settings
from app.models import UserProfile, ApplicationResult, JobListing

logger = logging.getLogger(__name__)


class FirebaseService:
    """Service for interacting with Firebase."""

    def __init__(self):
        """Initialize Firebase connection."""
        self._db: Optional[firestore.client] = None
        self._initialized = False

    def initialize(self) -> None:
        """Initialize Firebase Admin SDK."""
        if self._initialized:
            return

        try:
            # Check if Firebase is already initialized
            firebase_admin.get_app()
            logger.info("Firebase already initialized")
        except ValueError:
            # Initialize Firebase
            if os.path.exists(settings.firebase_credentials_path):
                cred = credentials.Certificate(settings.firebase_credentials_path)
                firebase_admin.initialize_app(cred, {
                    'projectId': settings.firebase_project_id,
                })
                logger.info("Firebase initialized successfully")
            else:
                logger.warning(
                    f"Firebase credentials not found at {settings.firebase_credentials_path}. "
                    "Running in mock mode."
                )

        self._db = firestore.client()
        self._initialized = True

    @property
    def db(self) -> firestore.client:
        """Get Firestore database instance."""
        if not self._initialized:
            self.initialize()
        return self._db

    async def save_user_profile(self, profile: UserProfile) -> bool:
        """Save or update user profile."""
        try:
            if not self._db:
                logger.warning("Firebase not initialized, using mock mode")
                return True

            profile_dict = profile.model_dump(mode='json')
            profile_dict['updated_at'] = datetime.utcnow()
            
            self.db.collection('users').document(profile.user_id).set(
                profile_dict, merge=True
            )
            logger.info(f"Saved profile for user {profile.user_id}")
            return True
        except Exception as e:
            logger.error(f"Error saving user profile: {e}")
            return False

    async def get_user_profile(self, user_id: str) -> Optional[UserProfile]:
        """Retrieve user profile by ID."""
        try:
            if not self._db:
                logger.warning("Firebase not initialized, returning mock profile")
                return self._get_mock_user_profile(user_id)

            doc = self.db.collection('users').document(user_id).get()
            if doc.exists:
                return UserProfile(**doc.to_dict())
            return None
        except Exception as e:
            logger.error(f"Error retrieving user profile: {e}")
            return None

    async def save_application_result(self, result: ApplicationResult) -> bool:
        """Save application result."""
        try:
            if not self._db:
                logger.warning("Firebase not initialized, using mock mode")
                return True

            result_dict = result.model_dump(mode='json')
            
            self.db.collection('applications').document(result.application_id).set(
                result_dict
            )
            
            # Also add to user's application history
            self.db.collection('users').document(result.user_id).collection(
                'applications'
            ).document(result.application_id).set(result_dict)
            
            logger.info(f"Saved application result {result.application_id}")
            return True
        except Exception as e:
            logger.error(f"Error saving application result: {e}")
            return False

    async def get_application_result(
        self, application_id: str
    ) -> Optional[ApplicationResult]:
        """Retrieve application result by ID."""
        try:
            if not self._db:
                logger.warning("Firebase not initialized, returning mock result")
                return None

            doc = self.db.collection('applications').document(application_id).get()
            if doc.exists:
                return ApplicationResult(**doc.to_dict())
            return None
        except Exception as e:
            logger.error(f"Error retrieving application result: {e}")
            return None

    async def get_user_applications(
        self, user_id: str, limit: int = 50
    ) -> List[ApplicationResult]:
        """Get user's application history."""
        try:
            if not self._db:
                logger.warning("Firebase not initialized, returning empty list")
                return []

            docs = (
                self.db.collection('users')
                .document(user_id)
                .collection('applications')
                .order_by('applied_at', direction=firestore.Query.DESCENDING)
                .limit(limit)
                .stream()
            )
            
            return [ApplicationResult(**doc.to_dict()) for doc in docs]
        except Exception as e:
            logger.error(f"Error retrieving user applications: {e}")
            return []

    async def save_job_listing(self, job: JobListing) -> bool:
        """Save or update a job listing to Firestore."""
        try:
            if not self._db:
                logger.warning("Firebase not initialized, using mock mode")
                return True

            job_dict = job.model_dump(mode='json')
            # Ensure posted_date is set
            job_dict['posted_date'] = job_dict.get('posted_date') or datetime.utcnow()

            doc_id = job.job_id if job.job_id else f"job_{int(datetime.utcnow().timestamp())}"
            self.db.collection('jobs').document(doc_id).set(job_dict, merge=True)
            logger.info(f"Saved job listing {doc_id}")
            return True
        except Exception as e:
            logger.error(f"Error saving job listing: {e}")
            return False

    async def get_jobs(self, keywords: Optional[List[str]] = None, locations: Optional[List[str]] = None, limit: int = 50) -> List[JobListing]:
        """Retrieve job listings with optional basic filtering.

        Note: Firestore text search is limited; this does simple client-side filtering
        after retrieving recent jobs.
        """
        try:
            if not self._db:
                logger.warning("Firebase not initialized, returning empty job list")
                return []

            # Fetch recent jobs ordered by posted_date
            docs = (
                self.db.collection('jobs')
                .order_by('posted_date', direction=firestore.Query.DESCENDING)
                .limit(limit * 2)
                .stream()
            )

            jobs = [JobListing(**doc.to_dict()) for doc in docs]

            # Basic keyword/location filtering in Python
            def matches(job: JobListing) -> bool:
                if keywords:
                    k_match = any(k.lower() in (job.title + " " + job.description).lower() for k in keywords)
                    if not k_match:
                        return False
                if locations:
                    if job.location and job.location.lower() not in [l.lower() for l in locations]:
                        return False
                return True

            filtered = [j for j in jobs if matches(j)]
            # Return up to requested limit
            return filtered[:limit]
        except Exception as e:
            logger.error(f"Error retrieving jobs: {e}")
            return []

    async def get_auto_apply_requests_for_user(self, user_id: str, limit: int = 50):
        """Retrieve auto-apply request history for a user."""
        try:
            if not self._db:
                logger.warning("Firebase not initialized, returning empty requests list")
                return []

            # Try the optimized query first (requires composite index)
            try:
                docs = (
                    self.db.collection('auto_apply_requests')
                    .where('user_id', '==', user_id)
                    .order_by('started_at', direction=firestore.Query.DESCENDING)
                    .limit(limit)
                    .stream()
                )
                results = [doc.to_dict() for doc in docs]
                logger.info(f"Retrieved {len(results)} auto-apply requests for user {user_id} using indexed query")
                return results
            except Exception as index_error:
                # If composite index doesn't exist, fall back to simple query + Python filtering
                logger.warning(f"Composite index not available, using fallback query: {str(index_error)[:100]}")
                
                # Fetch all recent auto-apply requests (simple query, no index needed)
                docs = (
                    self.db.collection('auto_apply_requests')
                    .order_by('started_at', direction=firestore.Query.DESCENDING)
                    .limit(limit * 3)  # Get more to account for filtering
                    .stream()
                )
                
                # Filter by user_id in Python
                all_docs = [doc.to_dict() for doc in docs]
                filtered_results = [doc for doc in all_docs if doc.get('user_id') == user_id][:limit]
                
                logger.info(f"Retrieved {len(filtered_results)} auto-apply requests for user {user_id} using fallback filtering")
                
                # Log the index creation URL if available
                if "console.firebase.google.com" in str(index_error):
                    logger.warning(f"To improve performance, create the Firebase index at the URL in the error message")
                
                return filtered_results

        except Exception as e:
            logger.error(f"Error retrieving auto-apply requests: {e}")
            return []

    async def save_auto_apply_status(self, request_id: str, status_data) -> bool:
        """Save auto-apply request status."""
        try:
            if not self._db:
                logger.warning("Firebase not initialized, using mock mode")
                return True

            from app.models import AutoApplyResponse
            
            # Convert to dict and handle datetime serialization
            status_dict = status_data.model_dump(mode='json')
            
            self.db.collection('auto_apply_requests').document(request_id).set(
                status_dict, merge=True
            )
            
            logger.info(f"Saved auto-apply status for request {request_id}")
            return True
        except Exception as e:
            logger.error(f"Error saving auto-apply status: {e}")
            return False

    async def get_auto_apply_status(self, request_id: str):
        """Retrieve auto-apply request status."""
        try:
            if not self._db:
                logger.warning("Firebase not initialized, returning None")
                return None

            from app.models import AutoApplyResponse
            
            doc = self.db.collection('auto_apply_requests').document(request_id).get()
            if doc.exists:
                return AutoApplyResponse(**doc.to_dict())
            return None
        except Exception as e:
            logger.error(f"Error retrieving auto-apply status: {e}")
            return None

    def _get_mock_user_profile(self, user_id: str) -> UserProfile:
        """Get mock user profile for development."""
        from app.models import JobPreferences
        
        return UserProfile(
            user_id=user_id,
            full_name="Ashish Kumar",
            email="ashish@example.com",
            phone="+1234567890",
            skills=["Python", "FastAPI", "Node.js", "React", "AI/ML", "LangChain"],
            experience_years=6,
            education="Bachelor's in Computer Science",
            preferences=JobPreferences(
                keywords=["backend developer", "software engineer", "AI engineer"],
                locations=["Remote", "San Francisco", "New York"],
                job_types=["Full-time", "Contract"],
                experience_levels=["Senior", "Lead"],
            )
        )


# Global Firebase service instance
firebase_service = FirebaseService()
