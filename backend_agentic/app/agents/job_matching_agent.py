"""Job Matching Agent - Analyzes job-candidate fit with 80% threshold."""
import logging
from crewai import Agent
from app.config import settings
from app.tools.matching_tools import (
    calculate_skill_match,
    analyze_experience_match,
    calculate_job_fit_score
)

logger = logging.getLogger(__name__)


def create_job_matching_agent() -> Agent:
    """
    Create and configure the Job Matching Agent.
    
    This agent is responsible for:
    - Analyzing user profile against job requirements
    - Calculating skill match percentages
    - Evaluating experience fit
    - Scoring overall job fit (only recommend >80% matches)
    - Providing detailed reasoning for recommendations
    
    Returns:
        Configured CrewAI Agent for job matching
    """
    return Agent(
        role="Skills Matching Analyst",
        goal=f"Evaluate job-candidate compatibility and recommend only jobs with {settings.match_threshold * 100}% or higher match",
        backstory="""You are a highly analytical talent matching specialist with expertise in 
        evaluating candidate qualifications against job requirements. You have deep understanding 
        of skill taxonomies, experience levels, and job market standards. Your analytical approach 
        combines quantitative matching algorithms with qualitative assessment of candidate fit. 
        You excel at identifying transferable skills and understanding the weight of different 
        requirements. Your recommendations are data-driven and precise - you never recommend a 
        job unless you're confident it's a strong match (80% or higher). You understand that 
        quality applications are more important than quantity.""",
        tools=[
            calculate_skill_match,
            analyze_experience_match,
            calculate_job_fit_score
        ],
        verbose=True,
        allow_delegation=False,
        max_iter=settings.max_agent_iterations,
        llm=settings.crewai_model
    )


def get_job_matching_task_description(user_profile: dict, jobs_data: list, max_applications: int) -> str:
    """
    Generate the task description for the job matching agent.
    
    Args:
        user_profile: User profile dictionary
        jobs_data: List of job dictionaries to analyze
        max_applications: Maximum number of jobs to recommend
    
    Returns:
        Detailed task description
    """
    return f"""
    Analyze the compatibility between the user profile and {len(jobs_data)} job opportunities.
    
    User Profile Summary:
    - Skills: {', '.join(user_profile.get('skills', []))}
    - Experience: {user_profile.get('experience_years', 0)} years
    - Preferences: {user_profile.get('preferences', {})}
    
    Your task:
    1. For EACH job in the provided list, use your tools to:
       a) Calculate skill match percentage using calculate_skill_match tool
          - Compare user skills with job requirements
          - Identify matching and missing skills
       
       b) Analyze experience fit using analyze_experience_match tool
          - Check if user's experience aligns with job requirements
          - Consider over-qualification and under-qualification
       
       c) Calculate overall job fit score using calculate_job_fit_score tool
          - Combine skill match, experience, and preferences
          - Generate final score (0-100%)
    
    2. Apply strict filtering criteria:
       - ONLY recommend jobs with overall fit score >= {settings.match_threshold * 100}%
       - Jobs below this threshold should be marked as "not recommended"
    
    3. Rank the recommended jobs by their fit scores (highest first)
    
    4. Select top {max_applications} jobs with highest scores
    
    5. For each recommended job, provide:
       - Job ID and title
       - Overall fit score
       - Skill match percentage
       - Matching skills list
       - Missing skills list
       - Experience match analysis
       - Detailed reasoning for recommendation
       - Why this job is a good fit for the candidate
    
    CRITICAL: Do not recommend any job with fit score below {settings.match_threshold * 100}%.
    Quality over quantity - it's better to recommend fewer jobs with high confidence.
    
    Expected output: A structured list of recommended jobs (fit score >= 80%) in JSON format,
    ranked by fit score, with comprehensive matching analysis for each.
    """
