"""
Abstract base repository interface.
Defines the contract for data access that the Service layer depends on.
This allows future migration to Supabase or other data sources.
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any


class BaseStockRepository(ABC):
    """Abstract base class for stock data repositories."""
    
    @abstractmethod
    def get_macro_data(self) -> Optional[Dict[str, Any]]:
        """
        Get global macro analysis data.
        Returns the entire macro analysis JSON or None if not available.
        """
        pass
    
    @abstractmethod
    def get_macro_schema(self) -> Optional[str]:
        """
        Get the LLM schema/instructions for macro analysis.
        Returns the content of macro_llm_schema.txt.
        """
        pass
    
    @abstractmethod
    def get_technical_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get technical analysis data for a specific stock symbol.
        Filters the technical JSON list by the symbol field.
        Returns the matching object or None if not found.
        """
        pass
    
    @abstractmethod
    def get_technical_schema(self) -> Optional[str]:
        """
        Get the LLM schema/instructions for technical analysis.
        Returns the content of technical_analysis_schema.txt.
        """
        pass
    
    @abstractmethod
    def get_fundamental_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get fundamental analysis data for a specific stock symbol.
        Filters the fundamental JSON list by the symbol field.
        Returns the matching object or None if not found.
        
        Note: Bank/Insurance stocks (XBANK/XSGRT) may not have fundamental data.
        """
        pass
    
    @abstractmethod
    def get_fundamental_schema(self) -> Optional[str]:
        """
        Get the LLM schema/instructions for fundamental analysis.
        Returns the content of llm_besleme_semasi.txt.
        """
        pass
