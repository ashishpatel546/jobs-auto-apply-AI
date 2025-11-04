import logging
import random
from datetime import datetime, timedelta
from typing import List
from app.models import JobListing
from app.services.firebase_service import firebase_service

logger = logging.getLogger(__name__)


class JobScraperService:
    """
    Service for scraping job listings from various sources.
    This is a simulated implementation for the prototype.
    In production, this would integrate with real job boards APIs.
    """

    def __init__(self):
        """Initialize job scraper service."""
        self.job_sources = ["LinkedIn", "Indeed", "Glassdoor", "AngelList"]
        logger.info("Job scraper service initialized")

    async def scrape_jobs(
        self, keywords: List[str], locations: List[str], max_results: int = 50
    ) -> List[JobListing]:
        """
        Scrape job listings based on search criteria.
        
        Args:
            keywords: List of job keywords to search for
            locations: List of locations to search in
            max_results: Maximum number of jobs to return
            
        Returns:
            List of JobListing objects
        """
        logger.info(
            f"Scraping jobs with keywords: {keywords}, locations: {locations}, "
            f"max_results: {max_results}"
        )
        
        # First try to fetch jobs from Firebase (created via API)
        try:
            jobs = await firebase_service.get_jobs(keywords=keywords, locations=locations, limit=max_results)
            if jobs:
                logger.info(f"Loaded {len(jobs)} jobs from Firestore")
                return jobs
        except Exception:
            logger.exception("Error fetching jobs from Firebase, falling back to simulated jobs")

        # Fallback: generate simulated job listings
        jobs = self._generate_simulated_jobs(keywords, locations, max_results)
        
        logger.info(f"Found {len(jobs)} job listings")
        return jobs

    def _generate_simulated_jobs(
        self, keywords: List[str], locations: List[str], count: int
    ) -> List[JobListing]:
        """Generate simulated job listings for prototype."""
        jobs = []
        
        companies = [
            "TechCorp", "InnovateLabs", "DataSystems Inc", "CloudNine", "AI Dynamics",
            "StartupHub", "Enterprise Solutions", "DevOps Masters", "CodeCraft",
            "FutureTech", "AgileWorks", "SmartSystems"
        ]
        
        job_titles = [
            "Senior Backend Developer", "Full Stack Engineer", "Software Engineer",
            "Backend Developer", "AI/ML Engineer", "DevOps Engineer",
            "Cloud Engineer", "Python Developer", "Node.js Developer",
            "API Developer", "Systems Engineer"
        ]
        
        job_types = ["Full-time", "Contract", "Full-time", "Full-time"]
        
        skills_pool = [
            ["Python", "FastAPI", "PostgreSQL", "Docker", "AWS"],
            ["Node.js", "Express", "MongoDB", "Redis", "Kubernetes"],
            ["React", "TypeScript", "Node.js", "GraphQL", "Jest"],
            ["Python", "Django", "Celery", "RabbitMQ", "MySQL"],
            ["Go", "gRPC", "Microservices", "Kafka", "ElasticSearch"],
            ["Java", "Spring Boot", "Hibernate", "Maven", "Jenkins"],
            ["Python", "TensorFlow", "PyTorch", "MLOps", "Kubernetes"],
        ]
        
        for i in range(count):
            keyword = random.choice(keywords) if keywords else "Software Engineer"
            location = random.choice(locations) if locations else "Remote"
            company = random.choice(companies)
            title = random.choice(job_titles)
            job_type = random.choice(job_types)
            requirements = random.choice(skills_pool)
            
            posted_days_ago = random.randint(1, 30)
            posted_date = datetime.utcnow() - timedelta(days=posted_days_ago)
            
            # Generate application deadline: 70% have future deadline, 30% already passed (for testing)
            if random.random() < 0.7:
                # Future deadline: 7 to 45 days from now
                deadline_days_ahead = random.randint(7, 45)
                application_deadline = datetime.utcnow() + timedelta(days=deadline_days_ahead)
            else:
                # Passed deadline: 1 to 10 days ago (for testing filter)
                deadline_days_ago = random.randint(1, 10)
                application_deadline = datetime.utcnow() - timedelta(days=deadline_days_ago)
            
            salary_ranges = [
                "$120,000 - $160,000",
                "$100,000 - $140,000",
                "$140,000 - $180,000",
                "$90,000 - $120,000",
                None
            ]
            
            description = self._generate_job_description(title, company, requirements)
            
            job = JobListing(
                job_id=f"job_{i+1}_{random.randint(1000, 9999)}",
                title=title,
                company=company,
                location=location,
                job_type=job_type,
                description=description,
                requirements=requirements,
                salary_range=random.choice(salary_ranges),
                posted_date=posted_date,
                application_deadline=application_deadline,
                application_url=f"https://jobs.example.com/apply/{i+1}",
                source=random.choice(self.job_sources)
            )
            jobs.append(job)
        
        return jobs

    def _generate_job_description(
        self, title: str, company: str, requirements: List[str]
    ) -> str:
        """Generate a realistic job description."""
        return f"""
{company} is seeking a talented {title} to join our growing team.

About the Role:
We are looking for an experienced professional to help build and scale our platform. 
You will work on challenging problems, collaborate with cross-functional teams, and 
have the opportunity to make a significant impact on our products.

Key Responsibilities:
- Design and develop scalable backend services and APIs
- Collaborate with product managers and frontend engineers
- Write clean, maintainable, and well-tested code
- Participate in code reviews and technical discussions
- Contribute to architectural decisions and best practices

Required Qualifications:
- {', '.join(requirements[:3])} experience
- Strong problem-solving and communication skills
- Experience with agile development methodologies
- Bachelor's degree in Computer Science or equivalent experience

Nice to Have:
- {', '.join(requirements[3:])} knowledge
- Experience with cloud platforms (AWS, GCP, Azure)
- Open source contributions

We offer competitive compensation, excellent benefits, and a collaborative work environment.
""".strip()


# Global job scraper service instance
job_scraper_service = JobScraperService()
