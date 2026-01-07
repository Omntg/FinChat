"""
Pydantic models for API request/response schemas.
"""
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Request model for the chat endpoint."""
    query: str = Field(..., description="User query for financial analysis")


class AnalysisModuleOutput(BaseModel):
    """Output from a single analysis module (Macro, Technical, or Fundamental)."""
    module_name: str
    analysis: str
    has_data: bool = True


class ChatResponse(BaseModel):
    """Response model for the chat endpoint."""
    symbol: Optional[str] = Field(None, description="Extracted stock symbol from query")
    macro_analysis: Optional[str] = Field(None, description="Macro market context summary")
    technical_analysis: Optional[str] = Field(None, description="Technical outlook")
    fundamental_analysis: Optional[str] = Field(None, description="Financial health analysis")
    synthesis: str = Field(..., description="Final holistic investment analysis")
    processing_info: Dict[str, Any] = Field(default_factory=dict, description="Processing metadata")


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = "healthy"
    version: str = "1.0.0"
