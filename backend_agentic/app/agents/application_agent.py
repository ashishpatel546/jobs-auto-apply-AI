"""Application Agent - Generates cover letters and submits applications."""
import logging
from crewai import Agent
from app.config import settings
from app.tools.application_tools import (
    generate_cover_letter_with_llm,
    submit_job_application,
    validate_application_data
)
from app.tools.firebase_tools import save_application_result

logger = logging.getLogger(__name__)


def create_application_agent() -> Agent:
    """
    Create and configure the Application Agent.
    
    This agent is responsible for:
    - Generating personalized cover letters
    - Validating application data
    - Submitting applications to job URLs
    - Saving results to Firebase
    - Handling errors and retries
    
    Returns:
        Configured CrewAI Agent for job applications
    """
    return Agent(
        role="Job Application Executor",
        goal="Submit high-quality job applications with personalized cover letters and track results",
        backstory="""You are a meticulous application specialist with expertise in crafting 
        compelling application materials and managing submission processes. You understand the 
        importance of personalization, attention to detail, and following application protocols. 
        You have experience with various job application systems and know how to handle technical 
        issues gracefully. Your strength lies in creating tailored cover letters that highlight 
        relevant qualifications while maintaining authenticity. You are thorough in validating 
        data before submission and diligent in tracking results. You never rush applications - 
        each one receives the care and attention it deserves.""",
        tools=[
            generate_cover_letter_with_llm,
            submit_job_application,
            validate_application_data,
            save_application_result
        ],
        verbose=True,
        allow_delegation=False,
        max_iter=settings.max_agent_iterations,
        llm=settings.crewai_model
    )


def get_application_task_description(user_profile: dict, recommended_jobs: list) -> str:
    """
    Generate the task description for the application agent.
    
    Args:
        user_profile: User profile dictionary
        recommended_jobs: List of recommended job dictionaries
    
    Returns:
        Detailed task description
    """
    return f"""
    Submit job applications for {len(recommended_jobs)} highly-matched opportunities.
    
    User Profile:
    - Name: {user_profile.get('full_name')}
    - Email: {user_profile.get('email')}
    - Skills: {', '.join(user_profile.get('skills', []))}
    - Experience: {user_profile.get('experience_years', 0)} years
    
    Your task for EACH recommended job:
    
    1. VALIDATE application data:
       - Use validate_application_data tool
       - Ensure all required fields are present
       - Check for any data quality issues
       - If validation fails, skip this job and log the reason
    
    2. GENERATE personalized cover letter:
       - Use generate_cover_letter_with_llm tool
       - Include user's name, relevant skills, and experience
       - Highlight why they're a great fit for this specific role
       - Tailor content to the company and job description
       - Keep it concise (3-4 paragraphs)
    
    3. SUBMIT application:
       - Use submit_job_application tool
       - Include user profile, cover letter, and job details
       - Handle any submission errors gracefully
       - Record the submission timestamp
    
    4. SAVE results to Firebase:
       - Use save_application_result tool
       - Create an ApplicationResult with:
         * Unique application_id (UUID)
         * job_id and user_id
         * Status (SUCCESS or FAILED)
         * Job title and company
         * Match score from previous analysis
         * Applied timestamp
         * Cover letter (first 200 characters)
         * Error message (if submission failed)
       - Save to Firebase for tracking
    
    5. TRACK statistics:
       - Count successful applications
       - Count failed applications
       - Log detailed error messages for failures
       - Provide summary of results
    
    ERROR HANDLING:
    - If validation fails: Skip job, log reason, continue to next
    - If cover letter generation fails: Use fallback template, continue
    - If submission fails: Log error, mark as FAILED, save to Firebase, continue
    - Never stop the entire process due to one failure
    
    Expected output: A comprehensive summary including:
    - Total applications attempted: {len(recommended_jobs)}
    - Successful submissions: [count]
    - Failed submissions: [count]
    - Detailed results for each application with status and any errors
    - Application IDs for all submissions
    
    Provide results in structured JSON format for easy parsing and storage.
    """
