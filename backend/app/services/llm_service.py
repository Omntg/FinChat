"""
LLM Service implementing the Map-Reduce pipeline with LangChain.
Orchestrates parallel analysis chains and synthesizes results.
"""
import asyncio
import json
import logging
import re
import os
from typing import Optional, Dict, Any, Tuple

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from ..repositories.base import BaseStockRepository

logger = logging.getLogger(__name__)


class AnalysisService:
    """
    Service layer implementing the Map-Reduce LLM pipeline.
    
    Pipeline Flow:
    1. Symbol Extraction (Rule-Based Regex)
    2. Parallel LLM Processing (Map Step):
       - Chain A: Macro Analysis
       - Chain B: Technical Analysis
       - Chain C: Fundamental Analysis
    3. Synthesis (Reduce Step):
       - Chain D: Senior CIO Synthesizer
    """
    
    # Regex pattern for Turkish stock symbols (4-5 uppercase letters)
    SYMBOL_PATTERN = re.compile(r'\b([A-Z]{4,5})\b')
    
    def __init__(
        self,
        repository: BaseStockRepository,
        api_key: str,
        base_url: str = "https://open.bigmodel.cn/api/paas/v4/",
        model_name: str = "glm-4.5-flash"
    ):
        """
        Initialize the analysis service.
        
        Args:
            repository: Data repository for fetching analysis data
            api_key: API key for LLM provider
            base_url: Base URL for the API
            model_name: Model to use (default: glm-4.5-flash for ZhipuAI)
        """
        self.repository = repository
        
        # Load model name from env if set, otherwise use default
        env_model = os.getenv("LLM_MODEL")
        if env_model:
            model_name = env_model

        # Check if debug logging is enabled
        self.debug_mode = os.getenv("LOG_LEVEL", "INFO").upper() == "DEBUG"

        # Initialize ChatOpenAI client (OpenAI-compatible API)
        self.llm = ChatOpenAI(
            model=model_name,
            api_key=api_key,
            base_url=base_url,
            temperature=0.1,
            max_retries=3
        )
        
        self.output_parser = StrOutputParser()
        
        # Semaphore to limit concurrent API requests
        # ZhipuAI has concurrency limit of 2
        self.semaphore = asyncio.Semaphore(2)
        
        logger.info(f"AnalysisService initialized with model: {model_name} (debug: {self.debug_mode})")
    
    def _log_debug(self, stage: str, data: Any) -> None:
        """
        Log detailed debug information if LOG_LEVEL=DEBUG.
        
        Args:
            stage: Name of the processing stage
            data: Data to log
        """
        if self.debug_mode:
            separator = "=" * 80
            logger.debug(f"\n{separator}")
            logger.debug(f"[DEBUG] STAGE: {stage}")
            logger.debug(separator)
            if isinstance(data, dict):
                logger.debug(json.dumps(data, ensure_ascii=False, indent=2))
            elif isinstance(data, str):
                logger.debug(data)
            else:
                logger.debug(str(data))
            logger.debug(f"{separator}\n")
    
    async def _run_with_semaphore(self, coro):
        """
        Execute a coroutine with semaphore to limit concurrent API requests.
        
        Args:
            coro: Coroutine to execute
            
        Returns:
            Result of the coroutine
        """
        async with self.semaphore:
            return await coro
    
    def extract_symbol(self, query: str) -> Optional[str]:
        """
        Extract stock symbol from query using regex.
        As per Master Plan: Do NOT use LLM for this.
        
        Args:
            query: User query string
            
        Returns:
            Extracted symbol or None if not found
        """
        # Search for uppercase 4-5 letter patterns
        matches = self.SYMBOL_PATTERN.findall(query.upper())
        
        if matches:
            symbol = matches[0]  # Take the first match
            logger.info(f"Extracted symbol: {symbol} from query: {query}")
            return symbol
        
        logger.info(f"No symbol found in query: {query}")
        return None
    
    async def _run_macro_chain(self) -> Tuple[str, bool]:
        """
        Run the Macro analysis chain (Chain A).
        
        Returns:
            Tuple of (analysis_text, has_data)
        """
        try:
            schema = self.repository.get_macro_schema()
            data = self.repository.get_macro_data()
            
            if not schema or not data:
                logger.warning("Missing macro schema or data")
                return "Makro analiz verisi bulunamadı.", False
            
            # Log raw repository data
            self._log_debug("MACRO_CHAIN - RAW REPOSITORY DATA", data)
            
            # Prepare JSON data string (full, not truncated)
            data_json = json.dumps(data, ensure_ascii=False, indent=2)
            
            # Build prompt: Schema (Instruction Manual) + JSON Data
            prompt = ChatPromptTemplate.from_messages([
                ("system", """{schema}

YUKARIDA VERİLEN KURALLARA UYARAK AŞAĞIDAKİ VERİYİ ANALİZ ET.
Yanıtını Türkçe olarak ver. Kısa ve öz ol ama önemli veri noktalarını (skorlar, yüzdeler) mutlaka belirt."""),
                ("user", """GÜNCEL VERİ (ANALYSIS DATA):
{data}

Bu makro verileri analiz ederek genel piyasa koşullarının bir özetini yap. 
BIST için genel görünümü belirt (Boğa/Ayı/Nötr) ve nedenlerini açıkla.""")
            ])
            
            # Log the raw input (prompt with data)
            raw_input = f"SYSTEM:\n{schema}\n\nUSER:\nGÜNCEL VERİ (ANALYSIS DATA):\n{data_json}"
            self._log_debug("MACRO_CHAIN - RAW LLM INPUT", raw_input)
            
            chain = prompt | self.llm | self.output_parser
            
            result = await chain.ainvoke({
                "schema": schema,
                "data": data_json
            })
            
            # Log the raw output
            self._log_debug("MACRO_CHAIN - RAW LLM OUTPUT", result)
            
            return result, True
            
        except Exception as e:
            logger.error(f"Error in macro chain: {e}")
            return f"Makro analiz hatası: {str(e)}", False
    
    async def _run_technical_chain(self, symbol: str) -> Tuple[str, bool]:
        """
        Run the Technical analysis chain (Chain B).
        
        Args:
            symbol: Stock symbol to analyze
            
        Returns:
            Tuple of (analysis_text, has_data)
        """
        try:
            schema = self.repository.get_technical_schema()
            data = self.repository.get_technical_data(symbol)
            
            if not schema:
                logger.warning("Missing technical schema")
                return "Teknik analiz şeması bulunamadı.", False
            
            if not data:
                logger.info(f"No technical data for symbol: {symbol}")
                return f"{symbol} için teknik analiz verisi bulunamadı.", False
            
            # Log raw repository data
            self._log_debug(f"TECHNICAL_CHAIN ({symbol}) - RAW REPOSITORY DATA", data)
            
            # Prepare JSON data string (full, not truncated)
            data_json = json.dumps(data, ensure_ascii=False, indent=2)
            
            # Build prompt: Schema (Instruction Manual) + JSON Data
            prompt = ChatPromptTemplate.from_messages([
                ("system", """{schema}

YUKARIDA VERİLEN KURALLARA UYARAK AŞAĞIDAKİ VERİYİ ANALİZ ET.
Yanıtını Türkçe olarak ver. Skorların DEĞİŞİMLERİNE (delta) özellikle dikkat et.
Destek/direnç seviyelerini ve stop-loss önerilerini belirt."""),
                ("user", """HİSSE VERİSİ (ANALYSIS DATA):
{data}

{symbol} hissesinin teknik analizini yap.
1. Trend durumu ve momentum
2. Kanal pozisyonu
3. Likidite değerlendirmesi
4. Kritik fiyat seviyeleri (destek/direnç)
5. Risk değerlendirmesi (ATR, Stop-Loss)""")
            ])
            
            # Log the raw input
            raw_input = f"SYSTEM:\n{schema}\n\nUSER:\nHİSSE VERİSİ ({symbol}):\n{data_json}"
            self._log_debug(f"TECHNICAL_CHAIN ({symbol}) - RAW LLM INPUT", raw_input)
            
            chain = prompt | self.llm | self.output_parser
            
            result = await chain.ainvoke({
                "schema": schema,
                "data": data_json,
                "symbol": symbol
            })
            
            # Log the raw output
            self._log_debug(f"TECHNICAL_CHAIN ({symbol}) - RAW LLM OUTPUT", result)
            
            return result, True
            
        except Exception as e:
            logger.error(f"Error in technical chain for {symbol}: {e}")
            return f"Teknik analiz hatası: {str(e)}", False
    
    async def _run_fundamental_chain(self, symbol: str) -> Tuple[str, bool]:
        """
        Run the Fundamental analysis chain (Chain C).
        
        Args:
            symbol: Stock symbol to analyze
            
        Returns:
            Tuple of (analysis_text, has_data)
        
        Note: Bank/Insurance stocks may not have fundamental data.
        """
        try:
            schema = self.repository.get_fundamental_schema()
            data = self.repository.get_fundamental_data(symbol)
            
            if not schema:
                logger.warning("Missing fundamental schema")
                return "Temel analiz şeması bulunamadı.", False
            
            if not data:
                # GRACEFUL HANDLING: Skip fundamental chain for stocks without data
                logger.info(f"No fundamental data for symbol: {symbol} (possibly bank/insurance)")
                return f"{symbol} için temel analiz verisi bulunamadı (Banka/Sigorta sektörü veri kapsamı dışında olabilir).", False
            
            # Log raw repository data
            self._log_debug(f"FUNDAMENTAL_CHAIN ({symbol}) - RAW REPOSITORY DATA", data)
            
            # Prepare JSON data string (full, not truncated)
            data_json = json.dumps(data, ensure_ascii=False, indent=2)
            
            # Build prompt: Schema (Instruction Manual) + JSON Data
            prompt = ChatPromptTemplate.from_messages([
                ("system", """{schema}

YUKARIDA VERİLEN KURALLARA UYARAK AŞAĞIDAKİ VERİYİ ANALİZ ET.
Yanıtını Türkçe olarak ver. 
Risk uyarılarını (varsa) en başta belirt.
Otorite modellerinin (Piotroski, Altman, Beneish) sonuçlarını yorumla."""),
                ("user", """ŞİRKET FİNANSAL VERİSİ (ANALYSIS DATA):
{data}

{symbol} şirketinin finansal sağlık analizini yap:
1. Genel skor ve rating değerlendirmesi
2. Güçlü ve zayıf yönler
3. Karlılık, büyüme ve borçluluk durumu
4. Otorite modelleri yorumu (Piotroski F, Altman Z, Beneish M)
5. Risk özeti ve yatırımcı için önemli uyarılar""")
            ])
            
            # Log the raw input
            raw_input = f"SYSTEM:\n{schema}\n\nUSER:\nŞİRKET FİNANSAL VERİSİ ({symbol}):\n{data_json}"
            self._log_debug(f"FUNDAMENTAL_CHAIN ({symbol}) - RAW LLM INPUT", raw_input)
            
            chain = prompt | self.llm | self.output_parser
            
            result = await chain.ainvoke({
                "schema": schema,
                "data": data_json,
                "symbol": symbol
            })
            
            # Log the raw output
            self._log_debug(f"FUNDAMENTAL_CHAIN ({symbol}) - RAW LLM OUTPUT", result)
            
            return result, True
            
        except Exception as e:
            logger.error(f"Error in fundamental chain for {symbol}: {e}")
            return f"Temel analiz hatası: {str(e)}", False
    
    async def _run_synthesis_chain(
        self,
        symbol: Optional[str],
        macro_analysis: str,
        technical_analysis: str,
        fundamental_analysis: str,
        has_technical: bool,
        has_fundamental: bool
    ) -> str:
        """
        Run the Synthesis chain (Chain D - The "Reduce" Step).
        
        CRITICAL CONSTRAINT from Master Plan:
        - MUST NOT truncate or lose specific data points
        - Must act as "Senior Chief Investment Officer"
        - Prioritize risk warnings from Macro
        - Highlight opportunities from Technical/Fundamental
        
        Returns:
            Synthesized investment analysis
        """
        import time
        start_time = time.time()
        
        try:
            # Build context about available data
            data_context = []
            if symbol:
                data_context.append(f"Analiz edilen hisse: {symbol}")
            else:
                data_context.append("Genel piyasa analizi (belirli bir hisse seçilmedi)")
            
            if not has_technical:
                data_context.append("⚠️ Teknik analiz verisi eksik")
            if not has_fundamental:
                data_context.append("⚠️ Temel analiz verisi eksik")
            
            # BALANCED SYNTHESIS PROMPT - Not too strict, not too short
            system_prompt = """Sen Kıdemli Baş Yatırım Sorumlusu (Senior Chief Investment Officer) rolündesin.
Görevin, farklı analiz modüllerinden gelen verileri sentezleyerek kapsamlı bir yatırım raporu hazırlamak.

KURALLAR:
1. Alt modüllerin verdiği spesifik veri noktalarını (fiyatlar, oranlar, skorlar) koru
2. Makro modülden gelen risk uyarılarına öncelik ver
3. Teknik ve Temel modüllerden gelen fırsatları vurgula
4. Eksik veri varsa belirt

ÇIKTI YAPISI:
## 1. YÖNETİCİ ÖZETİ
- Hissenin genel durumu (2-3 cümle)
- AL/SAT/TUT önerisi
- Risk seviyesi (Düşük/Orta/Yüksek)

## 2. MAKRO ÖZET
- Önemli makro göstergeleri ve skorları

## 3. TEKNİK ÖZET  
- Trend, momentum, destek/direnç seviyeleri

## 4. TEMEL ÖZET
- Genel skor, rating ve önemli uyarılar

## 5. SONUÇ VE STRATEJİ
- Kısa özet ve yatırım stratejisi"""

            user_prompt = """{context}

=== MAKRO ANALİZ ===
{macro}

=== TEKNİK ANALİZ ===
{technical}

=== TEMEL ANALİZ ===
{fundamental}

Bu üç analizi sentezleyerek yatırım raporu hazırla. Önemli sayıları ve skorları koru."""

            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                ("user", user_prompt)
            ])
            
            # Log the raw input
            context_str = "\n".join(data_context)
            self._log_debug("SYNTHESIS_CHAIN - RAW LLM INPUT", f"CONTEXT:\n{context_str}\n\n[Macro: {len(macro_analysis)} chars, Technical: {len(technical_analysis)} chars, Fundamental: {len(fundamental_analysis)} chars]")
            
            chain = prompt | self.llm | self.output_parser
            
            result = await chain.ainvoke({
                "context": context_str,
                "macro": macro_analysis,
                "technical": technical_analysis,
                "fundamental": fundamental_analysis
            })
            
            elapsed = time.time() - start_time
            logger.info(f"Synthesis chain completed in {elapsed:.2f}s, output: {len(result)} chars")
            
            # Log the raw output
            self._log_debug("SYNTHESIS_CHAIN - RAW LLM OUTPUT", result)
            
            return result
            
        except Exception as e:
            logger.error(f"Error in synthesis chain: {e}")
            return f"Sentez hatası: {str(e)}"
    
    async def analyze(self, query: str) -> Dict[str, Any]:
        """
        Main analysis pipeline entry point.
        
        Args:
            query: User query string
            
        Returns:
            Dictionary with all analysis results
        """
        # Step 1: Extract symbol (Rule-Based)
        symbol = self.extract_symbol(query)
        
        # Step 2: Parallel LLM Processing (Map Step)
        logger.info(f"Starting parallel analysis for symbol: {symbol or 'GENERAL'}")
        
        if symbol:
            # Run all three chains in parallel with semaphore to limit concurrency to 2
            # This prevents 429 errors from ZhipuAI's concurrency limit
            results = await asyncio.gather(
                self._run_with_semaphore(self._run_macro_chain()),
                self._run_with_semaphore(self._run_technical_chain(symbol)),
                self._run_with_semaphore(self._run_fundamental_chain(symbol))
            )
            
            macro_analysis, macro_has_data = results[0]
            technical_analysis, technical_has_data = results[1]
            fundamental_analysis, fundamental_has_data = results[2]
        else:
            # No symbol: Only run macro analysis
            macro_analysis, macro_has_data = await self._run_macro_chain()
            technical_analysis = "Belirli bir hisse sembolü tespit edilmedi. Lütfen sorgunuzda hisse sembolünü belirtin (örn: THYAO, GARAN, ASELS)."
            fundamental_analysis = "Hisse sembolü olmadan temel analiz yapılamaz."
            technical_has_data = False
            fundamental_has_data = False
        
        # Step 3: Synthesis (Reduce Step)
        logger.info("Starting synthesis chain")
        synthesis = await self._run_synthesis_chain(
            symbol=symbol,
            macro_analysis=macro_analysis,
            technical_analysis=technical_analysis,
            fundamental_analysis=fundamental_analysis,
            has_technical=technical_has_data,
            has_fundamental=fundamental_has_data
        )
        
        return {
            "symbol": symbol,
            "macro_analysis": macro_analysis,
            "technical_analysis": technical_analysis,
            "fundamental_analysis": fundamental_analysis,
            "synthesis": synthesis,
            "processing_info": {
                "has_macro_data": macro_has_data,
                "has_technical_data": technical_has_data,
                "has_fundamental_data": fundamental_has_data
            }
        }
