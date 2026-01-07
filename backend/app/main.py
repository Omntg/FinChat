"""
FastAPI application main entry point.
Configures CORS, loads environment variables, and initializes the application.
"""
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routes import router, initialize_service

# Configure logging
log_level = os.getenv("LOG_LEVEL", "INFO")
logging.basicConfig(
    level=getattr(logging, log_level.upper(), logging.INFO),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.
    """
    # Load environment variables from backend/.env
    backend_dir = Path(__file__).resolve().parent.parent
    env_path = backend_dir / ".env"
    
    if env_path.exists():
        load_dotenv(env_path)
        logger.info(f"Loaded environment from: {env_path}")
    else:
        logger.warning(f".env file not found at: {env_path}")
    
    # Create FastAPI app
    app = FastAPI(
        title="FinChat API",
        description="Financial Analysis Engine for BIST stocks using LangChain Map-Reduce pipeline",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc"
    )
    
    # Configure CORS (allow all origins for development as per Master Plan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include routes
    app.include_router(router)
    
    # Initialize the analysis service on startup
    @app.on_event("startup")
    async def startup_event():
        api_key = os.getenv("LLM_API_KEY")
        base_url = os.getenv("LLM_BASE_URL", "https://open.bigmodel.cn/api/paas/v4/")
        
        if not api_key:
            logger.error("LLM_API_KEY not found in environment variables!")
            raise ValueError("LLM_API_KEY environment variable is required")
        
        initialize_service(api_key=api_key, base_url=base_url)
        logger.info(f"FinChat API started. Base URL: {base_url}")
    
    return app


# Create the app instance
app = create_app()
