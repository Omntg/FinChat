# PROJECT SPECIFICATION: FinChat Modular Backend (FastAPI + LangChain)

## 1. Project Goal
Build a scalable, modular **FastAPI** backend that acts as a financial analysis engine. The system must process user queries about stock markets by orchestrating three distinct existing data modules (Macro, Technical, Fundamental) using **LangChain**.

## 2. Context & Directory Structure
The project root is `C:\Users\osman\Projects\FinChat`.
The backend will be created in a new folder: `backend/`.
The backend MUST access existing data/schema files located in sibling directories.

**Existing Directories (Read-Only Source):**
1.  **Macro Module (`../makro_dalga_analiz_modulu/`)**
    *   Data: `macro_analysis.json` (Single object, global market data).
    *   Prompt Schema: `macro_llm_schema.txt`.
2.  **Technical Module (`../teknik_analiz_modulu/`)**
    *   Data: `final_analysis_payload.json` (List of objects. Key identifier: `"Sembol"`).
    *   Prompt Schema: `technical_analysis_schema.txt`.
3.  **Fundamental Module (`../temel_analiz_modulu/`)**
    *   Data: `final_financial_analysis_payload.json` (List of objects. Key identifier: `"Hisse_Sembolu"` in `"1_KIMLIK_VE_OZET"`).
    *   Prompt Schema: `llm_besleme_semasi.txt`.

## 3. Architectural Requirements

### A. Core Design Pattern: Repository Pattern (Crucial)
You must abstract data access to allow for future DB migration (Supabase).
*   Create an abstract base class `BaseStockRepository`.
*   Implement `JsonFileStockRepository` that reads the local JSON files mentioned above.
*   **Constraint:** The Service layer must NOT know about JSON files; it should only call methods like `get_technical_data(symbol)`.

### B. The Logic Pipeline (Map-Reduce with Parallelism)
When a request comes (e.g., "Analyze THYAO"):

1.  **Symbol Extraction (Rule-Based):**
    *   Do NOT use an LLM for this. Use Regex (e.g., `\b[A-Z]{4,5}\b`) to find the stock symbol in the query.
    *   If no symbol is found, return a generic market analysis (Macro only).

2.  **Parallel LLM Processing (The "Map" Step):**
    *   Use `asyncio` or LangChain `RunnableParallel` to run 3 independent LLM chains concurrently:
        *   **Chain A (Macro):** Input: `macro_analysis.json` + `macro_llm_schema.txt`. Output: Market Context Summary.
        *   **Chain B (Technical):** Input: Filtered JSON for Symbol + `technical_analysis_schema.txt`. Output: Technical Outlook.
        *   **Chain C (Fundamental):** Input: Filtered JSON for Symbol + `llm_besleme_semasi.txt`. Output: Financial Health.

3.  **Synthesis (The "Reduce" Step):**
    *   **Chain D (Synthesizer):** Takes the outputs of A, B, and C.
    *   **CRITICAL CONSTRAINT:** The Synthesizer MUST NOT truncate, summarize away, or lose the specific data points (prices, ratios, scores) provided by the sub-modules.
    *   *Output Structure:* It should present the detailed findings of each module (Macro, Technical, Fundamental) clearly first, and *then* provide a holistic "Final Verdict" or strategy that connects these dots.

### C. Tech Stack & Environment
*   **Language:** Python 3.9+
*   **Framework:** FastAPI
*   **Orchestration:** LangChain (Use stable `langchain-core` and `langchain-openai`).
*   **LLM Provider:** Use `ChatOpenAI` client pointing to **GLM-4.5-Flash** (ZhipuAI).
    *   *Configuration:* 
        *   Base URL MUST be set to: `https://open.bigmodel.cn/api/paas/v4/`
        *   API Key must be loaded from `.env`.
        *   Enable `max_retries=3` for stability.
*   **Dependency Management:** 
    *   Create a `requirements.txt` with specific versions to avoid conflicts (e.g., `pydantic>=2.0`).
    *   Assume execution inside a `.venv`.
*   **Web Standard:** Implement `CORSMiddleware` in FastAPI to allow future frontend connections (allow origins `*` for now).

## 4. Implementation Steps for AI Coder

1.  **Setup:** Initialize `backend/` folder, `requirements.txt`, and `.env` template.
2.  **Domain Layer:** Define Pydantic models for the Data structures (Macro, Technical, Fundamental).
3.  **Data Layer:** Implement the `JsonFileRepository`. 
    *   **Path Logic:** Use `pathlib` to resolve sibling directories relative to the backend.
    *   **Encoding:** ALWAYS use `encoding="utf-8"` when opening JSON files.
    *   **Missing Files:** If a JSON file is missing, return a default empty structure or `None`, do NOT crash.
    *   **Parsing Logic (CRITICAL):**
        *   **Technical Data:** It is a List. You must iterate through it. The Symbol is nested: `item["1_VARLIK_KIMLIK"]["Sembol"]`.
        *   **Fundamental Data:** It is a List. The Symbol is nested: `item["1_KIMLIK_VE_OZET"]["Hisse_Sembolu"]`.
        *   **Macro Data:** It is a Single Object. Read the whole file.
4.  **Service Layer:** Implement the LangChain pipeline (LCEL recommended).
    *   **Prompt Strategy (CRITICAL):**
        *   For each module, creating the Chain involves TWO inputs:
            1.  **Context/Rules:** Read the content of the corresponding `.txt` schema file (e.g., `macro_llm_schema.txt`).
            2.  **Data:** The JSON payload retrieved from the Repository.
        *   **Construction:** The System Prompt MUST start with the `.txt` content (The "Instruction Manual"), followed by the JSON data labeled clearly as "ANALYSIS DATA".
    *   *Synthesizer Persona:* The final merging LLM must be instructed to act as a "Senior Chief Investment Officer", prioritizing risk warnings from the Macro module while highlighting opportunities from Technical/Fundamental modules.
5.  **API Layer:** Create `POST /api/v1/chat` endpoint accepting `{"query": "..."}`.
6.  **Main:** `run.py` entry point.

## 5. Important Notes
*   **Bank/Insurance Logic:** The Fundamental module does not contain XBANK/XSGRT. If the repository returns `None` for fundamental data, the pipeline must handle this gracefully (skip Fundamental chain, proceed with others) without crashing.
*   **Path Handling:** Use `pathlib` to reliably locate the sibling directories regardless of where the script is run from.
