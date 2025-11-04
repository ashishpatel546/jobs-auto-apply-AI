"""Matching tools for CrewAI job matching agent."""
import logging
import json
from typing import List, Dict
from crewai.tools import tool

logger = logging.getLogger(__name__)


@tool("Calculate Skill Match Percentage")
def calculate_skill_match(user_skills: List[str], job_requirements: List[str]) -> str:
    """
    Calculate the percentage match between user skills and job requirements.
    
    Args:
        user_skills: List of skills the user possesses
        job_requirements: List of skills required by the job
    
    Returns:
        JSON string with match percentage, matching skills, and missing skills
    """
    try:
        if not user_skills or not job_requirements:
            return json.dumps({
                "match_percentage": 0.0,
                "matching_skills": [],
                "missing_skills": job_requirements,
                "total_required": len(job_requirements),
                "total_matched": 0
            })
        
        # Normalize to lowercase for comparison
        user_skills_lower = [s.lower().strip() for s in user_skills]
        job_requirements_lower = [r.lower().strip() for r in job_requirements]
        
        # Find matches
        matching_skills = []
        for req in job_requirements:
            req_lower = req.lower().strip()
            if req_lower in user_skills_lower:
                matching_skills.append(req)
            else:
                # Check for partial matches (e.g., "python" in "python 3")
                for skill in user_skills_lower:
                    if req_lower in skill or skill in req_lower:
                        matching_skills.append(req)
                        break
        
        # Remove duplicates
        matching_skills = list(set(matching_skills))
        
        # Find missing skills
        missing_skills = [req for req in job_requirements if req not in matching_skills]
        
        # Calculate percentage
        match_percentage = (len(matching_skills) / len(job_requirements)) * 100 if job_requirements else 0
        
        result = {
            "match_percentage": round(match_percentage, 2),
            "matching_skills": matching_skills,
            "missing_skills": missing_skills,
            "total_required": len(job_requirements),
            "total_matched": len(matching_skills)
        }
        
        logger.info(f"Skill match calculated: {match_percentage:.2f}% ({len(matching_skills)}/{len(job_requirements)})")
        return json.dumps(result)
    
    except Exception as e:
        logger.error(f"Error calculating skill match: {e}")
        return json.dumps({"error": str(e), "match_percentage": 0.0})


@tool("Analyze Experience Match")
def analyze_experience_match(user_experience_years: int, job_experience_requirement: str) -> str:
    """
    Analyze if user's experience matches job requirements.
    
    Args:
        user_experience_years: Years of experience the user has
        job_experience_requirement: Job's experience requirement (e.g., "3-5 years", "Senior", "Mid-Level")
    
    Returns:
        JSON string with experience match analysis
    """
    try:
        # Parse experience requirement
        requirement_lower = job_experience_requirement.lower()
        
        # Check for seniority levels
        seniority_map = {
            "junior": (0, 2),
            "entry": (0, 2),
            "mid": (2, 5),
            "mid-level": (2, 5),
            "senior": (5, 10),
            "lead": (7, 15),
            "principal": (10, 20),
            "staff": (8, 15)
        }
        
        required_years = None
        for level, (min_years, max_years) in seniority_map.items():
            if level in requirement_lower:
                required_years = (min_years, max_years)
                break
        
        # Try to extract numeric years
        if not required_years:
            import re
            numbers = re.findall(r'\d+', job_experience_requirement)
            if numbers:
                min_val = int(numbers[0])
                max_val = int(numbers[-1]) if len(numbers) > 1 else min_val + 3
                required_years = (min_val, max_val)
        
        if not required_years:
            # Default assumption
            required_years = (0, 100)
        
        # Check match
        matches = required_years[0] <= user_experience_years <= required_years[1]
        over_qualified = user_experience_years > required_years[1]
        under_qualified = user_experience_years < required_years[0]
        
        result = {
            "matches": matches,
            "user_experience": user_experience_years,
            "required_min": required_years[0],
            "required_max": required_years[1],
            "over_qualified": over_qualified,
            "under_qualified": under_qualified,
            "analysis": "Perfect match" if matches else ("Over-qualified" if over_qualified else "Under-qualified")
        }
        
        logger.info(f"Experience match: {result['analysis']}")
        return json.dumps(result)
    
    except Exception as e:
        logger.error(f"Error analyzing experience match: {e}")
        return json.dumps({"error": str(e), "matches": False})


@tool("Calculate Overall Job Fit Score")
def calculate_job_fit_score(skill_match_data: dict, experience_match_data: dict, user_preferences: dict, job_data: dict) -> str:
    """
    Calculate an overall job fit score combining skills, experience, and preferences.
    
    Args:
        skill_match_data: Results from skill matching
        experience_match_data: Results from experience matching
        user_preferences: User's job preferences
        job_data: Job listing data
    
    Returns:
        JSON string with overall fit score (0-100) and detailed breakdown
    """
    try:
        # Weights for different factors
        SKILL_WEIGHT = 0.60  # 60%
        EXPERIENCE_WEIGHT = 0.20  # 20%
        PREFERENCE_WEIGHT = 0.20  # 20%
        
        # Skill score
        skill_score = skill_match_data.get("match_percentage", 0)
        
        # Experience score
        exp_matches = experience_match_data.get("matches", False)
        exp_over = experience_match_data.get("over_qualified", False)
        exp_under = experience_match_data.get("under_qualified", False)
        
        if exp_matches:
            experience_score = 100
        elif exp_over:
            experience_score = 80  # Slight penalty for over-qualification
        elif exp_under:
            experience_score = 50  # More penalty for under-qualification
        else:
            experience_score = 70
        
        # Preference score
        preference_score = 100  # Default
        
        # Check job type preference
        user_job_types = user_preferences.get("job_types", [])
        job_type = job_data.get("job_type", "")
        if user_job_types and job_type not in user_job_types:
            preference_score -= 20
        
        # Check location preference
        user_locations = user_preferences.get("locations", [])
        job_location = job_data.get("location", "")
        if user_locations:
            location_match = any(loc.lower() in job_location.lower() for loc in user_locations)
            if not location_match:
                preference_score -= 20
        
        # Ensure preference_score is not negative
        preference_score = max(0, preference_score)
        
        # Calculate weighted overall score
        overall_score = (
            skill_score * SKILL_WEIGHT +
            experience_score * EXPERIENCE_WEIGHT +
            preference_score * PREFERENCE_WEIGHT
        )
        
        result = {
            "overall_score": round(overall_score, 2),
            "skill_score": skill_score,
            "experience_score": experience_score,
            "preference_score": preference_score,
            "breakdown": {
                "skills_weight": f"{SKILL_WEIGHT * 100}%",
                "experience_weight": f"{EXPERIENCE_WEIGHT * 100}%",
                "preference_weight": f"{PREFERENCE_WEIGHT * 100}%"
            },
            "recommended": overall_score >= 80.0  # 80% threshold
        }
        
        logger.info(f"Overall job fit score: {overall_score:.2f}% (Recommended: {result['recommended']})")
        return json.dumps(result)
    
    except Exception as e:
        logger.error(f"Error calculating job fit score: {e}")
        return json.dumps({"error": str(e), "overall_score": 0, "recommended": False})
