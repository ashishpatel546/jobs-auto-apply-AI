from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8001  # Different port for agentic backend
    environment: str = "development"
    log_level: str = "INFO"
    
    # CORS
    cors_origins: str = "http://localhost:3000,http://localhost:3001"
    
    # OpenAI Configuration
    openai_api_key: str
    openai_model: str = "gpt-4-turbo-preview"
    ai_temperature: float = 0.7
    
    # Firebase Configuration
    firebase_credentials_path: str = "../backend/auto-reply-73b18-firebase-adminsdk-fbsvc-b4c722b79b.json"
    firebase_project_id: str = ""
    firebase_database_url: str = ""
    
    # CrewAI Configuration
    crewai_model: str = "gpt-4-turbo-preview"
    crewai_temperature: float = 0.3
    match_threshold: float = 0.80  # 80% minimum match
    max_agent_iterations: int = 5
    
    # Application Settings
    max_jobs_per_run: int = 10

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Convert CORS origins string to list."""
        return [origin.strip() for origin in self.cors_origins.split(",")]


# Global settings instance
settings = Settings()
