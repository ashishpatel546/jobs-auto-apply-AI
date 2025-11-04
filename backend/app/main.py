"""Main FastAPI application."""
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api import auto_apply_router
from app.services import firebase_service
from app.models import HealthCheckResponse

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting AI Auto-Apply Backend Service")
    logger.info(f"Environment: {settings.environment}")
    
    # Initialize Firebase
    try:
        firebase_service.initialize()
        logger.info("Firebase initialized successfully")
    except Exception as e:
        logger.warning(f"Firebase initialization failed: {e}. Running in mock mode.")
    
    yield
    
    # Shutdown
    logger.info("Shutting down AI Auto-Apply Backend Service")


# Create FastAPI app
app = FastAPI(
    title="AI Auto-Apply Backend",
    description="Backend service for AI-powered job auto-application feature",
    version="0.1.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auto_apply_router)


@app.get("/", tags=["root"])
async def root():
    """Root endpoint."""
    return {
        "message": "AI Auto-Apply Backend API",
        "version": "0.1.0",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health", response_model=HealthCheckResponse, tags=["health"])
async def health_check():
    """Health check endpoint."""
    services_status = {}
    
    # Check Firebase
    try:
        firebase_service.initialize()
        services_status["firebase"] = "connected" if firebase_service._initialized else "disconnected"
    except Exception:
        services_status["firebase"] = "error"
    
    # Check OpenAI (basic check)
    from app.services import ai_service
    services_status["openai"] = "configured" if ai_service.client else "not_configured"
    
    return HealthCheckResponse(
        status="healthy",
        timestamp=datetime.utcnow(),
        version="0.1.0",
        services=services_status
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.environment == "development"
    )
