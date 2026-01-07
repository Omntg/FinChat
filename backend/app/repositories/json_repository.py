"""
JSON File implementation of the Stock Repository.
Reads data from local JSON files in sibling directories.
"""
import json
import logging
from pathlib import Path
from typing import Optional, Dict, Any

from .base import BaseStockRepository

logger = logging.getLogger(__name__)


class JsonFileStockRepository(BaseStockRepository):
    """
    Repository implementation that reads from JSON files.
    Uses pathlib to resolve sibling directories relative to the backend folder.
    """
    
    def __init__(self, backend_dir: Optional[Path] = None):
        """
        Initialize the repository with path resolution.
        
        Args:
            backend_dir: Path to the backend directory. If None, resolves from this file's location.
        """
        if backend_dir is None:
            # Resolve from this file's location: repositories -> app -> backend -> project_root
            self._backend_dir = Path(__file__).resolve().parent.parent.parent
        else:
            self._backend_dir = Path(backend_dir).resolve()
        
        self._project_root = self._backend_dir.parent
        
        # Define paths to sibling modules
        self._macro_dir = self._project_root / "makro_dalga_analiz_modulu"
        self._technical_dir = self._project_root / "teknik_analiz_modulu"
        self._fundamental_dir = self._project_root / "temel_analiz_modulu"
        
        # Cache for loaded data (loaded lazily)
        self._technical_data_cache: Optional[list] = None
        self._fundamental_data_cache: Optional[list] = None
        
        logger.info(f"Repository initialized. Project root: {self._project_root}")
    
    def _read_json_file(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """
        Safely read and parse a JSON file.
        Always uses UTF-8 encoding as specified in the Master Plan.
        """
        try:
            if not file_path.exists():
                logger.warning(f"JSON file not found: {file_path}")
                return None
            
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from {file_path}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")
            return None
    
    def _read_text_file(self, file_path: Path) -> Optional[str]:
        """
        Safely read a text file.
        Always uses UTF-8 encoding.
        """
        try:
            if not file_path.exists():
                logger.warning(f"Text file not found: {file_path}")
                return None
            
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")
            return None
    
    def _load_technical_data(self) -> list:
        """Load and cache technical analysis data."""
        if self._technical_data_cache is None:
            file_path = self._technical_dir / "final_analysis_payload.json"
            data = self._read_json_file(file_path)
            self._technical_data_cache = data if isinstance(data, list) else []
            logger.info(f"Loaded {len(self._technical_data_cache)} technical analysis records")
        return self._technical_data_cache
    
    def _load_fundamental_data(self) -> list:
        """Load and cache fundamental analysis data."""
        if self._fundamental_data_cache is None:
            file_path = self._fundamental_dir / "final_financial_analysis_payload.json"
            data = self._read_json_file(file_path)
            self._fundamental_data_cache = data if isinstance(data, list) else []
            logger.info(f"Loaded {len(self._fundamental_data_cache)} fundamental analysis records")
        return self._fundamental_data_cache
    
    # =========================================================================
    # Macro Data Methods
    # =========================================================================
    
    def get_macro_data(self) -> Optional[Dict[str, Any]]:
        """
        Get global macro analysis data.
        Macro data is a single object (not a list).
        """
        file_path = self._macro_dir / "macro_analysis.json"
        return self._read_json_file(file_path)
    
    def get_macro_schema(self) -> Optional[str]:
        """Get the LLM schema for macro analysis."""
        file_path = self._macro_dir / "macro_llm_schema.txt"
        return self._read_text_file(file_path)
    
    # =========================================================================
    # Technical Data Methods
    # =========================================================================
    
    def get_technical_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get technical analysis data for a specific stock symbol.
        
        PARSING LOGIC (from Master Plan):
        - Technical data is a List
        - Symbol is nested at: item["1_VARLIK_KIMLIK"]["Sembol"]
        """
        data_list = self._load_technical_data()
        symbol_upper = symbol.upper()
        
        for item in data_list:
            try:
                # Navigate the nested structure as specified in Master Plan
                item_symbol = item.get("1_VARLIK_KIMLIK", {}).get("Sembol", "")
                if item_symbol.upper() == symbol_upper:
                    logger.debug(f"Found technical data for symbol: {symbol}")
                    return item
            except (KeyError, TypeError, AttributeError) as e:
                logger.warning(f"Error parsing technical data item: {e}")
                continue
        
        logger.info(f"No technical data found for symbol: {symbol}")
        return None
    
    def get_technical_schema(self) -> Optional[str]:
        """Get the LLM schema for technical analysis."""
        file_path = self._technical_dir / "technical_analysis_schema.txt"
        return self._read_text_file(file_path)
    
    # =========================================================================
    # Fundamental Data Methods
    # =========================================================================
    
    def get_fundamental_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get fundamental analysis data for a specific stock symbol.
        
        PARSING LOGIC (from Master Plan):
        - Fundamental data is a List
        - Symbol is nested at: item["1_KIMLIK_VE_OZET"]["Hisse_Sembolu"]
        
        Note: Bank/Insurance stocks (XBANK/XSGRT) may not have fundamental data.
        """
        data_list = self._load_fundamental_data()
        symbol_upper = symbol.upper()
        
        for item in data_list:
            try:
                # Navigate the nested structure as specified in Master Plan
                item_symbol = item.get("1_KIMLIK_VE_OZET", {}).get("Hisse_Sembolu", "")
                if item_symbol.upper() == symbol_upper:
                    logger.debug(f"Found fundamental data for symbol: {symbol}")
                    return item
            except (KeyError, TypeError, AttributeError) as e:
                logger.warning(f"Error parsing fundamental data item: {e}")
                continue
        
        logger.info(f"No fundamental data found for symbol: {symbol}")
        return None
    
    def get_fundamental_schema(self) -> Optional[str]:
        """Get the LLM schema for fundamental analysis."""
        file_path = self._fundamental_dir / "llm_besleme_semasi.txt"
        return self._read_text_file(file_path)
