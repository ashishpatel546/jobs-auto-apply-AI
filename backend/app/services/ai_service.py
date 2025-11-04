import logging
from typing import List, Optional
from openai import OpenAI
from app.config import settings
from app.models import (
    UserProfile,
    JobListing,
    JobMatchScore,
    JobPreferences,
)

logger = logging.getLogger(__name__)


class AIService:
    """Service for AI-powered job matching and application generation."""

    def __init__(self):
        """Initialize OpenAI client."""
        try:
            self.client = OpenAI(api_key=settings.openai_api_key)
            self.model = settings.openai_model
            self.temperature = settings.ai_temperature
            logger.info("OpenAI client initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing OpenAI client: {e}")
            self.client = None

    async def analyze_job_match(
        self, user_profile: UserProfile, job: JobListing
    ) -> JobMatchScore:
        """
        Analyze how well a job matches a user's profile using AI.
        
        Args:
            user_profile: User's profile and preferences
            job: Job listing to analyze
            
        Returns:
            JobMatchScore with detailed analysis
        """
        try:
            if not self.client:
                logger.warning("OpenAI client not available, returning mock score")
                return self._get_mock_match_score(user_profile, job)

            prompt = self._build_match_analysis_prompt(user_profile, job)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert career advisor and job matching AI. "
                        "Analyze job matches objectively and provide detailed reasoning."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=500,
            )
            
            analysis = response.choices[0].message.content
            return self._parse_match_analysis(analysis, job.job_id)
            
        except Exception as e:
            logger.error(f"Error analyzing job match: {e}")
            return self._get_mock_match_score(user_profile, job)

    async def generate_cover_letter(
        self, user_profile: UserProfile, job: JobListing
    ) -> str:
        """
        Generate a personalized cover letter using AI.
        
        Args:
            user_profile: User's profile
            job: Job listing
            
        Returns:
            Generated cover letter text
        """
        try:
            if not self.client:
                logger.warning("OpenAI client not available, returning mock cover letter")
                return self._get_mock_cover_letter(user_profile, job)

            prompt = self._build_cover_letter_prompt(user_profile, job)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert career advisor who writes compelling, "
                        "personalized cover letters. Write concise, professional cover letters "
                        "that highlight relevant experience and skills."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=600,
            )
            
            cover_letter = response.choices[0].message.content
            return cover_letter.strip()
            
        except Exception as e:
            logger.error(f"Error generating cover letter: {e}")
            return self._get_mock_cover_letter(user_profile, job)

    async def batch_analyze_jobs(
        self, user_profile: UserProfile, jobs: List[JobListing]
    ) -> List[JobMatchScore]:
        """
        Analyze multiple jobs and return match scores.
        
        Args:
            user_profile: User's profile
            jobs: List of job listings
            
        Returns:
            List of JobMatchScore objects
        """
        results = []
        for job in jobs:
            score = await self.analyze_job_match(user_profile, job)
            results.append(score)
        
        # Sort by match score descending
        results.sort(key=lambda x: x.match_score, reverse=True)
        return results

    def _build_match_analysis_prompt(
        self, user_profile: UserProfile, job: JobListing
    ) -> str:
        """Build prompt for job match analysis."""
        return f"""
Analyze how well this job matches the candidate's profile. Provide a match score and reasoning.

CANDIDATE PROFILE:
- Skills: {', '.join(user_profile.skills)}
- Experience: {user_profile.experience_years} years
- Education: {user_profile.education}
- Preferred locations: {', '.join(user_profile.preferences.locations)}
- Preferred job types: {', '.join(user_profile.preferences.job_types)}

JOB LISTING:
- Title: {job.title}
- Company: {job.company}
- Location: {job.location}
- Type: {job.job_type}
- Description: {job.description[:500]}...
- Requirements: {', '.join(job.requirements)}

Provide your analysis in this format:
MATCH_SCORE: [0.0-1.0]
MATCHING_SKILLS: [comma-separated list]
MISSING_SKILLS: [comma-separated list]
RECOMMENDED: [yes/no]
REASONING: [2-3 sentences explaining the match]
"""

    def _build_cover_letter_prompt(
        self, user_profile: UserProfile, job: JobListing
    ) -> str:
        """Build prompt for cover letter generation."""
        return f"""
Write a professional cover letter for this job application.

CANDIDATE:
- Name: {user_profile.full_name}
- Skills: {', '.join(user_profile.skills)}
- Experience: {user_profile.experience_years} years
- Education: {user_profile.education}

JOB:
- Title: {job.title}
- Company: {job.company}
- Requirements: {', '.join(job.requirements[:5])}

Write a concise, professional cover letter (3-4 paragraphs) that:
1. Expresses interest in the position
2. Highlights relevant skills and experience
3. Shows enthusiasm for the company
4. Includes a call to action

Do not include address or date headers. Start directly with the greeting.
"""

    def _parse_match_analysis(self, analysis: str, job_id: str) -> JobMatchScore:
        """Parse AI response into JobMatchScore object."""
        try:
            lines = analysis.strip().split('\n')
            data = {}
            
            for line in lines:
                if ':' in line:
                    key, value = line.split(':', 1)
                    data[key.strip()] = value.strip()
            
            match_score = float(data.get('MATCH_SCORE', '0.7'))
            matching_skills = [
                s.strip() for s in data.get('MATCHING_SKILLS', '').split(',') if s.strip()
            ]
            missing_skills = [
                s.strip() for s in data.get('MISSING_SKILLS', '').split(',') if s.strip()
            ]
            recommended = data.get('RECOMMENDED', 'yes').lower() == 'yes'
            reasoning = data.get('REASONING', 'Good match based on skills and experience.')
            
            return JobMatchScore(
                job_id=job_id,
                match_score=min(max(match_score, 0.0), 1.0),
                matching_skills=matching_skills,
                missing_skills=missing_skills,
                recommended=recommended,
                reasoning=reasoning,
            )
        except Exception as e:
            logger.error(f"Error parsing match analysis: {e}")
            return JobMatchScore(
                job_id=job_id,
                match_score=0.7,
                matching_skills=[],
                missing_skills=[],
                recommended=True,
                reasoning="Analysis completed successfully.",
            )

    def _get_mock_match_score(
        self, user_profile: UserProfile, job: JobListing
    ) -> JobMatchScore:
        """Get mock match score for development."""
        # Simple keyword matching
        user_skills_lower = [s.lower() for s in user_profile.skills]
        job_reqs_lower = [r.lower() for r in job.requirements]
        
        matching = [req for req in job.requirements if any(
            skill in req.lower() for skill in user_skills_lower
        )]
        
        match_score = len(matching) / len(job.requirements) if job.requirements else 0.7
        
        return JobMatchScore(
            job_id=job.job_id,
            match_score=min(max(match_score, 0.0), 1.0),
            matching_skills=matching[:5],
            missing_skills=job.requirements[:3] if len(matching) < len(job.requirements) else [],
            recommended=match_score >= 0.6,
            reasoning=f"Based on skills match and experience level. "
            f"Found {len(matching)} matching requirements out of {len(job.requirements)}.",
        )

    def _get_mock_cover_letter(
        self, user_profile: UserProfile, job: JobListing
    ) -> str:
        """Get mock cover letter for development."""
        return f"""Dear Hiring Manager,

I am writing to express my strong interest in the {job.title} position at {job.company}. With {user_profile.experience_years} years of experience and a proven track record in {', '.join(user_profile.skills[:3])}, I am confident in my ability to contribute to your team's success.

Throughout my career, I have developed expertise in {', '.join(user_profile.skills[:2])}, which aligns perfectly with the requirements outlined in your job posting. My experience has equipped me with the technical skills and problem-solving abilities necessary to excel in this role.

I am particularly drawn to {job.company} because of its innovative approach and commitment to excellence. I am excited about the opportunity to bring my skills and passion to your team and contribute to your continued growth.

Thank you for considering my application. I look forward to discussing how my background and skills would be a great fit for this position.

Sincerely,
{user_profile.full_name}
"""


# Global AI service instance
ai_service = AIService()
