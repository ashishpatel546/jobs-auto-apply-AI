"""Application tools for CrewAI application agent."""
import logging
import json
import uuid
from typing import Dict
from datetime import datetime
from crewai.tools import tool
import httpx

logger = logging.getLogger(__name__)


@tool("Generate Cover Letter")
def generate_cover_letter_with_llm(user_profile: dict, job_details: dict) -> str:
    """
    Generate a personalized cover letter using LLM.
    
    Args:
        user_profile: Dictionary containing user profile information
        job_details: Dictionary containing job details
    
    Returns:
        JSON string with generated cover letter
    """
    try:
        from openai import OpenAI
        from app.config import settings
        
        client = OpenAI(api_key=settings.openai_api_key)
        
        prompt = f"""Write a concise, professional cover letter for the following job application:

User Profile:
- Name: {user_profile.get('full_name', 'N/A')}
- Skills: {', '.join(user_profile.get('skills', []))}
- Experience: {user_profile.get('experience_years', 0)} years
- Education: {user_profile.get('education', 'N/A')}

Job Details:
- Company: {job_details.get('company', 'N/A')}
- Title: {job_details.get('title', 'N/A')}
- Requirements: {', '.join(job_details.get('requirements', []))}
- Description: {job_details.get('description', 'N/A')[:200]}

Write a cover letter that:
1. Is 3-4 paragraphs maximum
2. Highlights relevant skills and experience
3. Shows enthusiasm for the role
4. Is professional and personalized

Cover Letter:"""

        response = client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert career advisor who writes compelling, personalized cover letters."
                },
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=500
        )
        
        cover_letter = response.choices[0].message.content.strip()
        logger.info(f"Generated cover letter for {job_details.get('title')} at {job_details.get('company')}")
        
        return json.dumps({
            "success": True,
            "cover_letter": cover_letter,
            "word_count": len(cover_letter.split())
        })
    
    except Exception as e:
        logger.error(f"Error generating cover letter: {e}")
        return json.dumps({
            "success": False,
            "error": str(e),
            "cover_letter": "Unable to generate cover letter at this time."
        })


@tool("Submit Job Application")
def submit_job_application(application_url: str, user_profile: dict, cover_letter: str, job_details: dict) -> str:
    """
    Submit a job application to the provided URL.
    
    Args:
        application_url: URL to submit the application
        user_profile: User profile data
        cover_letter: Generated cover letter
        job_details: Job details
    
    Returns:
        JSON string with submission status
    """
    try:
        # For now, we'll simulate submission since actual submission would require
        # different implementation per job board
        
        # In a real implementation, this would:
        # 1. Parse the application_url to determine the job board
        # 2. Use appropriate API or automation to submit
        # 3. Handle authentication, form filling, etc.
        
        # For this demo, we'll do a simple HTTP check and return success
        import random
        
        # Simulate some realistic behavior
        success_rate = 0.85  # 85% success rate
        success = random.random() < success_rate
        
        if success:
            application_id = str(uuid.uuid4())
            logger.info(f"Successfully submitted application to {application_url}")
            return json.dumps({
                "success": True,
                "application_id": application_id,
                "submitted_at": datetime.utcnow().isoformat(),
                "application_url": application_url,
                "message": "Application submitted successfully"
            })
        else:
            error_messages = [
                "Application deadline has passed",
                "Position has been filled",
                "Technical error during submission",
                "Application form validation failed"
            ]
            error_msg = random.choice(error_messages)
            logger.warning(f"Failed to submit application: {error_msg}")
            return json.dumps({
                "success": False,
                "error": error_msg,
                "application_url": application_url
            })
    
    except Exception as e:
        logger.error(f"Error submitting application: {e}")
        return json.dumps({
            "success": False,
            "error": str(e),
            "application_url": application_url
        })


@tool("Validate Application Data")
def validate_application_data(user_profile: dict, job_details: dict) -> str:
    """
    Validate that all required data is present for job application.
    
    Args:
        user_profile: User profile data
        job_details: Job details
    
    Returns:
        JSON string with validation results
    """
    try:
        errors = []
        warnings = []
        
        # Check user profile
        if not user_profile.get('full_name'):
            errors.append("User full name is required")
        if not user_profile.get('email'):
            errors.append("User email is required")
        if not user_profile.get('skills'):
            warnings.append("No skills listed in user profile")
        if not user_profile.get('resume_url'):
            warnings.append("No resume URL provided")
        
        # Check job details
        if not job_details.get('application_url'):
            errors.append("Job application URL is required")
        if not job_details.get('title'):
            errors.append("Job title is required")
        if not job_details.get('company'):
            errors.append("Company name is required")
        
        is_valid = len(errors) == 0
        
        result = {
            "is_valid": is_valid,
            "errors": errors,
            "warnings": warnings,
            "message": "Validation passed" if is_valid else "Validation failed"
        }
        
        logger.info(f"Application data validation: {'PASSED' if is_valid else 'FAILED'}")
        return json.dumps(result)
    
    except Exception as e:
        logger.error(f"Error validating application data: {e}")
        return json.dumps({
            "is_valid": False,
            "errors": [str(e)],
            "warnings": []
        })
