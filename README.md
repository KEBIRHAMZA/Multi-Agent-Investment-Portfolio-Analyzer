# Multi-Agent Investment Portfolio Analyzer (Mini Project 3)

An academic multi-agent AI application built with **Python**, **LangGraph**, **LangChain**, **Google Gemini**, and **Tavily Search**. The system reads an investment portfolio from a JSON file, computes deterministic allocation and concentration metrics, retrieves relevant financial market news, and generates a structured Markdown investment analysis report.

---

## 1. Project Overview & Objectives

The goal of this project is to demonstrate **collaborative multi-agent orchestration** using a shared `LangGraph` state machine. Instead of relying on one monolithic LLM prompt, responsibilities are separated across four specialized agents:

1. **Deterministic Computation First:** Portfolio math, sector weights, and risk flags are computed accurately in Python without consuming LLM tokens.
2. **Grounded Market Research:** Live market context and source URLs are fetched in a single bounded Tavily search query.
3. **Structured Report Synthesis:** Google Gemini synthesizes verified portfolio numbers and retrieved market references into a clear 7-section Markdown report.
4. **Explicit Attribution:** The output distinguishes between calculated portfolio data, retrieved web sources, and AI-generated analysis.

---

## 2. Technologies Used & Their Roles

| Technology | Role in Project |
| :--- | :--- |
| **Python 3.12+** | Core programming language and deterministic financial math |
| **LangGraph** | Stateful graph orchestration, conditional routing, and shared state |
| **LangChain (`langchain-core`)** | Standard message and tool abstractions |
| **Google Gemini (`langchain-google-genai`)** | LLM used by the Document Writer Agent for Markdown synthesis |
| **Tavily API (`langchain-tavily`)** | Financial web search tool used by the Search Agent |
| **JSON** | Structured input format for portfolio holdings |
| **Markdown** | Final human-readable report saved to `reports/` |
| **python-dotenv** | Loads API keys and model configuration from `.env` |

---

## 3. Multi-Agent Architecture

![System Architecture Diagram](images/Architecture.png)

```mermaid
flowchart TD
    User["User / CLI (main.py)"] --> Start(["START"])
    Start --> Supervisor["Team Supervisor Agent"]

    Supervisor -->|"1. Portfolio missing"| ReadAgent["Read Portfolio Agent (Python Math)"]
    ReadAgent -->|"Writes portfolio_analysis"| Supervisor

    Supervisor -->|"2. Research missing"| SearchAgent["Search Agent (Tavily API)"]
    SearchAgent -->|"Writes market_research + URLs"| Supervisor

    Supervisor -->|"3. Coordinates writer_brief"| WriterAgent["Document Writer Agent (Gemini LLM)"]
    WriterAgent -->|"Writes Markdown report to reports/"| Supervisor

    Supervisor -->|"4. Report verified / Complete"| EndNode(["END"])
```

### Explanation of Each Agent

1. **Team Supervisor (`backend/app/agents/team_supervisor.py`)**
   - Central workflow coordinator implemented as a LangGraph node with a deterministic conditional router (`route_from_supervisor`).
   - Initializes the workflow, dispatches the Read Portfolio Agent, dispatches the Search Agent, collects both outputs into a coordinated `writer_brief`, dispatches the Document Writer Agent, and terminates the graph once the report is saved.
   - Uses zero LLM calls for routing decisions.

2. **Read Portfolio Agent (`backend/app/agents/read_portfolio_agent.py`)**
   - Reads and validates `data/portfolio.json` (or a custom JSON path).
   - Computes total invested capital, per-asset allocation percentages, sector breakdowns, purchase date ranges, and basic concentration/diversification risk flags using pure Python (`backend/app/tools/portfolio_tools.py`).
   - Does **not** call Gemini for arithmetic.

3. **Search Agent (`backend/app/agents/search_agent.py`)**
   - Builds one consolidated financial search query from the top portfolio tickers and sectors.
   - Calls the Tavily Search API (`backend/app/tools/search_tools.py`) with a bounded `max_results` limit to retrieve summarized market trends and source URLs.
   - Handles API errors or unavailability gracefully without inventing market data.

4. **Document Writer Agent (`backend/app/agents/document_writer_agent.py`)**
   - Receives the Supervisor's coordinated `writer_brief` (exact Python calculations + Tavily market snippets and URLs).
   - Uses the shared Google Gemini instance (`get_llm()`) to generate a structured 7-section Markdown report (`Introduction on Market Landscape`, `Portfolio Overview`, `Investment Strategy`, `Performance Analysis`, `Recommendations`, `Conclusion`, `References`).
   - Saves the generated report automatically inside the `reports/` directory.

---

## 4. LangGraph Workflow & Shared State Communication

All four agents communicate through a single shared `PortfolioState` TypedDict (`backend/app/graph/state.py`):

1. **Start:** `main.py` initializes `PortfolioState` with `portfolio_path` and `reports_dir` and invokes the compiled `StateGraph`.
2. **Supervisor Init:** `team_supervisor_node` checks `state` and routes to `read_portfolio_agent`.
3. **Portfolio Analysis:** `read_portfolio_node` populates `portfolio_metadata` and `portfolio_analysis`, then returns control to `team_supervisor_node`.
4. **Market Research:** `team_supervisor_node` sees `portfolio_analysis` is ready, routes to `search_agent`, which populates `market_research` and returns to `team_supervisor_node`.
5. **Coordination:** `team_supervisor_node` combines both outputs into `writer_brief` and routes to `document_writer_agent`.
6. **Report Generation:** `document_writer_node` calls Gemini once, writes the `.md` file into `reports/`, stores `report_path` and `report_markdown`, and returns to `team_supervisor_node`.
7. **Termination:** `team_supervisor_node` verifies `report_path` exists and routes to `END`.

---

## 5. System Diagrams

### Principal Use Case Diagram
![Principal Use Case Diagram](images/Usecase.png)

### Principal Sequence Diagram
![Principal Sequence Diagram](images/SequenceDiagram.png)

### Simple Project Class Diagram
![Simple Project Class Diagram](images/ClassDiagram.png)

---

## 6. Project Structure

```text
.
├── backend/
│   ├── __init__.py
│   ├── main.py                        # Backend CLI entry point
│   ├── requirements.txt               # Backend Python dependencies
│   └── app/
│       ├── __init__.py
│       ├── api.py                     # FastAPI wrapper for frontend integration
│       ├── agents/
│       │   ├── document_writer_agent.py
│       │   ├── read_portfolio_agent.py
│       │   ├── search_agent.py
│       │   └── team_supervisor.py
│       ├── config/
│       │   └── settings.py
│       ├── graph/
│       │   ├── state.py
│       │   └── workflow.py
│       └── tools/
│           ├── portfolio_tools.py
│           └── search_tools.py
├── app/
│   └── __init__.py                    # Compatibility alias for backend.app
├── data/
│   └── portfolio.json                 # Sample 6-asset, 5-sector academic portfolio
├── frontend/                          # React + Vite + Tailwind CSS financial dashboard
│   ├── src/
│   │   ├── api/client.js              # Axios client reading VITE_API_BASE_URL
│   │   ├── components/                # Navbar, StatCard, MarkdownContent
│   │   └── pages/                     # Dashboard, Portfolio, AI Analysis, Results
│   ├── .env.example                   # Frontend API URL template
│   └── package.json
├── images/
│   ├── Architecture.png               # System architecture diagram
│   ├── ClassDiagram.png               # Simplified project class diagram
│   ├── SequenceDiagram.png            # Principal sequence diagram
│   └── Usecase.png                    # Principal use case diagram
├── reports/
│   └── .gitkeep                       # Generated Markdown reports appear here
├── tests/
│   ├── test_api.py                    # FastAPI endpoint integration tests
│   └── test_portfolio_analyzer.py     # Unit & graph integration tests
├── .env.example                       # Template for API keys and Gemini model name
├── main.py                            # Compatibility CLI entry point
├── requirements.txt                   # Includes backend/requirements.txt
└── README.md                          # Project documentation
```

---

## 7. Installation Instructions

1. **Create and activate a virtual environment:**

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

   *(On macOS/Linux: `source .venv/bin/activate`)*

2. **Install dependencies:**

   ```powershell
   pip install -r requirements.txt
   ```

---

## 8. API Key Configuration

1. Copy `.env.example` to `.env`:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Open `.env` and fill in your API keys:

   ```env
   GOOGLE_API_KEY=your_google_gemini_api_key_here
   TAVILY_API_KEY=your_tavily_api_key_here
   GEMINI_MODEL=gemini-2.5-flash
   TAVILY_MAX_RESULTS=4
   ```

- **Google Gemini API Key:** Obtain from Google AI Studio.
- **Tavily API Key:** Obtain from [tavily.com](https://tavily.com/).
- **`GEMINI_MODEL`:** Optional override (defaults to `gemini-2.5-flash`).

---

## 9. How to Provide a Portfolio JSON File

By default, the analyzer reads `data/portfolio.json`, which contains 6 illustrative sample holdings across 5 sectors (`AAPL`, `MSFT`, `JNJ`, `JPM`, `XOM`, `PG`).

To analyze a custom portfolio, create a JSON file with an `assets` array (or a top-level array) where each asset contains:

- `symbol` (string, e.g. `"AAPL"`)
- `sector` (string, e.g. `"Technology"`)
- `quantity` (number)
- `purchase_price` (number)
- `total_invested` (number)
- `purchase_date` (string, `YYYY-MM-DD`)

Pass your custom file with `--portfolio`:

```powershell
python main.py --portfolio path\to\my_portfolio.json
```

---

## 10. Execution & Locating the Final Report

Run the analyzer with the default sample portfolio:

```powershell
python main.py
```

Or specify custom input/output paths:

```powershell
python main.py --portfolio data/portfolio.json --output-dir reports
```

Once finished, the Markdown report is written automatically to:

```text
reports/portfolio_report_YYYYMMDD_HHMMSS.md
```

### Example Execution Output

```text
=== Multi-Agent Investment Portfolio Analyzer (LangGraph) ===
Portfolio input : D:\MQL\S3\AI\Multy Agent\data\portfolio.json
Gemini model    : gemini-2.5-flash
Reports folder  : D:\MQL\S3\AI\Multy Agent\reports

Running LangGraph workflow...

--- Supervisor Execution Log ---
- Supervisor: initialized workflow; dispatching Read Portfolio Agent.
- Supervisor: collected portfolio metrics (6 assets, $11,783.00 total invested); dispatching Search Agent.
- Supervisor: collected market research (status=ok, sources=4); prepared coordinated brief for Document Writer Agent.
- Supervisor: verified final report at 'D:\MQL\S3\AI\Multy Agent\reports\portfolio_report_20261212_014500.md'; terminating workflow.

--- Agent Collaboration Sequence ---
  Team Supervisor (Init) -> Read Portfolio Agent -> Team Supervisor (Dispatch Search) -> Search Agent -> Team Supervisor (Coordinate Results) -> Document Writer Agent -> Team Supervisor (Complete)

--- Summary ---
  Total Invested : $11,783.00
  Assets / Sectors: 6 / 5
  Market Sources : 4 (ok)
  Report Saved   : D:\MQL\S3\AI\Multy Agent\reports\portfolio_report_20261212_014500.md
```

---

## 11. How API & Token Consumption Are Minimized

- **Single Shared Gemini Configuration:** One cached `ChatGoogleGenerativeAI` instance (`backend/app/config/settings.py`) configured via `GEMINI_MODEL`.
- **Zero-LLM Routing & Math:** Both the Team Supervisor's state routing and the Read Portfolio Agent's calculations run deterministically in Python.
- **Single Consolidated Tavily Search:** The Search Agent issues **one** combined search query covering the portfolio's holdings and sectors with `max_results=4` (configurable) and trims long snippets before passing them to Gemini.
- **Single LLM Generation Call:** Only the Document Writer Agent invokes Gemini, once per run, with no agent loops or redundant re-prompts.

---

## 12. Running the Web Frontend & FastAPI Backend

In addition to the CLI (`python main.py`), you can launch the web dashboard backed by FastAPI.

### A. Start the FastAPI Backend

From the project root (with `.venv` activated):

```powershell
uvicorn backend.app.api:app --reload --port 8000
```

The legacy `uvicorn app.api:app --reload --port 8000` command remains supported through the root compatibility package.

If Windows reports `PermissionError` for `SSLKEYLOGFILE`, the backend automatically removes that unusable inherited setting before loading the Gemini/AIOHTTP dependencies. No `.env` change is required.

Available endpoints:
- `GET /api/health` — Backend & key configuration status (keys are never exposed)
- `GET /api/portfolio` — Active portfolio holdings and deterministic metrics
- `POST /api/portfolio/upload` — Validate and activate an uploaded portfolio `.json` file
- `POST /api/portfolio/reset` — Reset back to `data/portfolio.json`
- `POST /api/analysis/start` — Trigger the 4-agent LangGraph workflow
- `GET /api/analysis/status/{job_id}` & `GET /api/analysis/latest` — Poll live per-agent progress and results
- `GET /api/reports`, `GET /api/reports/{filename}`, `GET /api/reports/{filename}/download` — Browse and download Markdown reports

### B. Start the React Frontend

Open a second PowerShell window in the project root:

1. Install frontend dependencies:

   ```powershell
   cd frontend
   npm install
   ```

2. Configure the backend URL in `frontend/.env` (copy from `frontend/.env.example`):

   ```env
   VITE_API_BASE_URL=http://localhost:8000
   ```

3. Start the Vite dev server:

   ```powershell
   npm run dev
   ```

4. Open the printed local URL (typically `http://localhost:5173`) in your browser.

To start the complete project, keep the backend terminal running on port 8000 and the frontend terminal running on port 5173.

---

## 13. Running Tests

To run all backend, LangGraph workflow, and FastAPI endpoint tests (no API keys required):

```powershell
python -m unittest discover -s tests -v
```