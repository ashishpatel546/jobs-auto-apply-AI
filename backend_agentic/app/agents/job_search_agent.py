"""Job Search Agent - Finds relevant jobs based on user preferences."""
import logging
from crewai import Agent
from app.config import settings
from app.tools.firebase_tools import search_firebase_jobs, get_user_profile

logger = logging.getLogger(__name__)


def create_job_search_agent() -> Agent:
    """
    Create and configure the Job Search Agent.
    
    This agent is responsible for:
    - Understanding user job preferences and requirements
    - Searching Firebase for relevant job listings
    - Filtering jobs by keywords, locations, and deadlines
    - Returning a curated list of potential jobs
    
    Returns:
        Configured CrewAI Agent for job searching
    """
    return Agent(
        role="Job Discovery Specialist",
        goal="Find the most relevant job opportunities that match user preferences and requirements",
        backstory="""You are an expert job search specialist with years of experience in 
        understanding job markets and matching candidates with opportunities. You have deep 
        knowledge of various job boards, company cultures, and industry requirements. Your 
        expertise lies in quickly identifying relevant job postings from large datasets and 
        filtering out opportunities that don't align with candidate preferences. You understand 
        the importance of application deadlines, location preferences, and job types.""",
        tools=[search_firebase_jobs, get_user_profile],
        verbose=True,
        allow_delegation=False,
        max_iter=settings.max_agent_iterations,
        llm=settings.crewai_model
    )


def get_job_search_task_description(user_id: str, max_applications: int) -> str:
    """
    Generate the task description for the job search agent.
    
    Args:
        user_id: User identifier
        max_applications: Maximum number of jobs to find
    
    Returns:
        Detailed task description
    """
    return f"""
    You MUST search for job opportunities for user {user_id} by following these exact steps:
    
    STEP 1: Get user profile
    - Call get_user_profile tool with user_id: {user_id}
    - Extract keywords from preferences.keywords field
    - Extract locations from preferences.locations field
    
    STEP 2: Search for jobs (MANDATORY)
    - Call search_firebase_jobs tool with:
      * keywords: the keywords list from user profile
      * locations: the locations list from user profile  
      * limit: {max_applications * 3}
    - This tool will return a JSON object with "jobs" array and "count"
    
    STEP 3: Return the results
    - Return the EXACT JSON output from search_firebase_jobs tool
    - Do NOT modify the structure
    - If no jobs found, return: {{"jobs": [], "count": 0}}
    
    CRITICAL: You MUST call search_firebase_jobs tool. Do not skip this step.
    If you encounter any errors, still attempt to call search_firebase_jobs with at least one keyword like ["software", "engineer"].
    
    Your final answer MUST be valid JSON with this exact structure:
    {{
        "jobs": [list of job objects],
        "count": number
    }}
    """
