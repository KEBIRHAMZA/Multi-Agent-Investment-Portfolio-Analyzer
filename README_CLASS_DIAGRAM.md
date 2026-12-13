# Simple Project Class Diagram

This README contains a simplified Mermaid class diagram of the project's main
structures and responsibilities. It shows the key Python types, LangGraph
nodes, tools, external services, and frontend/backend boundaries.

```mermaid
classDiagram
    direction LR

    class PortfolioState {
        <<TypedDict>>
        +portfolio_path: str
        +reports_dir: str
        +portfolio_analysis: dict
        +market_research: dict
        +writer_brief: dict
        +report_path: str
        +error: str
    }

    class Settings {
        <<dataclass>>
        +google_api_key: str
        +tavily_api_key: str
        +gemini_model: str
        +tavily_max_results: int
        +get_settings()
        +get_llm()
    }

    class PortfolioGraph {
        <<LangGraph>>
        +build_portfolio_graph()
        +run_portfolio_analysis()
    }

    class TeamSupervisor {
        <<LangGraph node>>
        +team_supervisor_node(state)
        +route_from_supervisor(state)
        +_build_writer_brief(state)
    }

    class ReadPortfolioAgent {
        <<LangGraph node>>
        +read_portfolio_node(state)
    }

    class SearchAgent {
        <<LangGraph node>>
        +search_node(state)
    }

    class DocumentWriterAgent {
        <<LangGraph node>>
        +document_writer_node(state)
    }

    class PortfolioTools {
        <<Python module>>
        +load_portfolio_json(path)
        +analyze_portfolio_metrics(assets)
    }

    class SearchTools {
        <<Python module>>
        +build_market_search_query(analysis)
        +run_market_search(query)
    }

    class FastAPIBackend {
        <<FastAPI>>
        +start_analysis()
        +get_analysis_status(job_id)
        +upload_portfolio()
        +get_reports()
    }

    class ReactFrontend {
        <<React>>
        +startAnalysis()
        +fetchAnalysisStatus(job_id)
        +fetchReportDetail(filename)
    }

    class Gemini {
        <<External service>>
        +invoke(messages)
    }

    class Tavily {
        <<External service>>
        +invoke(query)
    }

    class PortfolioJSON {
        <<File>>
        +assets
        +metadata
    }

    class MarkdownReport {
        <<File>>
        +report_markdown
    }

    ReactFrontend --> FastAPIBackend : HTTP
    FastAPIBackend --> PortfolioGraph : starts and streams
    PortfolioGraph *-- TeamSupervisor : routes
    PortfolioGraph *-- ReadPortfolioAgent : worker
    PortfolioGraph *-- SearchAgent : worker
    PortfolioGraph *-- DocumentWriterAgent : worker
    PortfolioGraph --> PortfolioState : passes
    TeamSupervisor --> PortfolioState : reads and updates
    ReadPortfolioAgent --> PortfolioTools : calls
    PortfolioTools --> PortfolioJSON : reads
    SearchAgent --> SearchTools : calls
    SearchTools --> Tavily : searches
    DocumentWriterAgent --> Settings : gets Gemini model
    DocumentWriterAgent --> Gemini : generates report
    DocumentWriterAgent --> MarkdownReport : writes
    FastAPIBackend --> PortfolioState : initializes
```

## Diagram Summary

- `PortfolioState` is the shared state passed between LangGraph nodes.
- `PortfolioGraph` compiles the supervisor and three specialized worker agents.
- `TeamSupervisor` decides which agent runs next using deterministic checks.
- `PortfolioTools` performs deterministic financial calculations in Python.
- `SearchTools` retrieves market information through Tavily.
- `DocumentWriterAgent` uses Gemini and writes the final Markdown report.
