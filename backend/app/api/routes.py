"""
FastAPI routes for the FinChat API.
"""
import logging
from fastapi import APIRouter, HTTPException, Depends

from ..models.schemas import ChatRequest, ChatResponse, HealthResponse
from ..services.llm_service import AnalysisService
from ..repositories.json_repository import JsonFileStockRepository

logger = logging.getLogger(__name__)

router = APIRouter()

# Dependency injection for the service
_analysis_service: AnalysisService = None


def get_analysis_service() -> AnalysisService:
    """Dependency to get the analysis service instance."""
    global _analysis_service
    if _analysis_service is None:
        raise HTTPException(
            status_code=500,
            detail="Analysis service not initialized. Please check server configuration."
        )
    return _analysis_service


def initialize_service(api_key: str, base_url: str):
    """Initialize the analysis service with configuration."""
    global _analysis_service
    repository = JsonFileStockRepository()
    _analysis_service = AnalysisService(
        repository=repository,
        api_key=api_key,
        base_url=base_url
    )
    logger.info("Analysis service initialized successfully")


@router.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return HealthResponse()


@router.post("/api/v1/chat", response_model=ChatResponse, tags=["Analysis"])
async def analyze_stock(
    request: ChatRequest,
    service: AnalysisService = Depends(get_analysis_service)
):
    """
    Main chat endpoint for financial analysis.
    
    Accepts a query and returns comprehensive analysis including:
    - Macro market context
    - Technical analysis (if symbol found)
    - Fundamental analysis (if symbol found and data available)
    - Synthesized investment recommendation
    """
    try:
        logger.info(f"Received analysis request: {request.query[:100]}...")
        
        result = await service.analyze(request.query)
        
        return ChatResponse(
            symbol=result["symbol"],
            macro_analysis=result["macro_analysis"],
            technical_analysis=result["technical_analysis"],
            fundamental_analysis=result["fundamental_analysis"],
            synthesis=result["synthesis"],
            processing_info=result["processing_info"]
        )
        
    except Exception as e:
        logger.error(f"Error processing request: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Analysis failed: {str(e)}"
        )
