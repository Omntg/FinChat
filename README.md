# FinChat - AI-Powered Financial Analysis Platform 🚀

FinChat is a comprehensive financial analysis system designed for the Borsa Istanbul (BIST) market. It integrates **Macroeconomic**, **Technical**, and **Fundamental** analysis modules into a unified, AI-driven chat interface, acting as an autonomous financial advisor.

The system uses **FastAPI** for the backend orchestration, **LangChain** for LLM management (specifically designed for GLM-4/OpenAI models), and **Next.js** for a modern, responsive frontend.

---

## 🏗️ Architecture Overview

The project follows a modular micro-service-like architecture where data generation is decoupled from the query engine.

### 1. 🧠 Core Analysis Modules (Data Engines)
These modules run independently (scheduled/batch) to generate rich JSON datasets that feed the AI.

*   **🌍 Macro Wave Analysis (`makro_dalga_analiz_modulu`):** 
    *   Analyzes global and local economic indicators (Inflation, Interest Rates, CDS).
    *   Generates a global market sentiment score (Bullish/Bearish) using econometric models.
*   **📈 Technical Analysis (`teknik_analiz_modulu`):**
    *   Processes TradingView data for all BIST stocks.
    *   Calculates specialized metrics: EMA Trends, Momentum (Z-Score), Linear Regression Channels, Liquidity, and Alpha Risk.
*   **📊 Fundamental Analysis (`temel_analiz_modulu`):**
    *   Parses quarterly financial statements (KAP).
    *   Scores companies based on Piotroski F-Score, Altman Z-Score, and Beneish M-Score.
    *   *Note: Excludes Banking (XBANK) and Insurance (XSGRT) sectors.*

### 2. ⚙️ Backend (The Brain)
*   **Framework:** FastAPI (Python)
*   **Orchestration:** LangChain
*   **Logic:** Implements a Map-Reduce pipeline:
    1.  **Map:** Parallelly consults Macro, Technical, and Fundamental "experts" (LLM chains).
    2.  **Reduce:** Synthesizes these insights into a final "Senior CIO" verdict.

### 3. 🖥️ Frontend (The Face)
*   **Framework:** Next.js (React) + TypeScript
*   **Styling:** Tailwind CSS + Shadcn UI
*   **Features:** Real-time chat interface, structured markdown rendering, interactive data visualization.

---

## 🛠️ Installation & Setup

### Prerequisites
*   **Python 3.9+**
*   **Node.js 18+**
*   **Git**

### 1. Clone the Repository
```bash
git clone https://github.com/Omntg/FinChat.git
cd FinChat
```

### 2. Backend Setup
Create a virtual environment and install dependencies.

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# Install Backend Dependencies
pip install -r backend/requirements.txt

# Install Analysis Module Dependencies (if you plan to run data pipelines)
pip install pandas numpy requests tvDatafeed
```

**Configuration:**
Create a `.env` file in the `backend/` directory:
```env
OPENAI_API_KEY=your_api_key_here
OPENAI_API_BASE=https://open.bigmodel.cn/api/paas/v4/ # Example for GLM-4
```

### 3. Frontend Setup
```bash
cd frontend
npm install
```

---

## 🚀 Usage

### Step 1: Generate Data (Optional but Recommended)
Before running the chat, ensure the analysis modules have generated the latest data files.

*   **Macro Data:** `python makro_dalga_analiz_modulu/main.py`
*   **Technical Data:** `teknik_analiz_modulu/run_pipeline.bat`
*   **Fundamental Data:** `temel_analiz_modulu/run_financial_pipeline.bat`

### Step 2: Start the Backend Server
```bash
# From project root
.venv\Scripts\activate
cd backend
python run_server.py
```
*Server will start at `http://localhost:8000`*

### Step 3: Start the Frontend
```bash
# Open a new terminal
cd frontend
npm run dev
```
*App will be available at `http://localhost:3000`*

---

## 📂 Project Structure

```text
FinChat/
├── backend/                  # FastAPI Application
│   ├── app/
│   │   ├── api/              # API Routes
│   │   ├── services/         # LangChain Logic
│   │   └── models/           # Pydantic Schemas
│   └── requirements.txt
├── frontend/                 # Next.js Application
│   ├── src/
│   │   ├── app/              # App Router
│   │   └── components/       # UI Components
│   └── package.json
├── makro_dalga_analiz_modulu/# Macro Analysis Scripts & Data
├── teknik_analiz_modulu/     # Technical Analysis Scripts & Data
└── temel_analiz_modulu/      # Fundamental Analysis Scripts & Data
```

---

## ⚠️ Disclaimer

**Not Financial Advice.** This software is for educational and research purposes only. The analysis provided by the AI is based on historical data and mathematical models, which may not predict future market movements accurately. Always conduct your own due diligence before making investment decisions.

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1.  Fork the project
2.  Create your feature branch (`git checkout -b feature/AmazingFeature`)
3.  Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4.  Push to the branch (`git push origin feature/AmazingFeature`)
5.  Open a Pull Request
