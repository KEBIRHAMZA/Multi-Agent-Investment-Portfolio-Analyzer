# Principal Sequence Diagram

This README contains the Mermaid sequence diagram for the application's
principal use case: starting a portfolio analysis and receiving a generated
Markdown report.

```mermaid
sequenceDiagram
    actor User
    participant Frontend as React Frontend
    participant API as FastAPI Backend
    participant Graph as LangGraph Workflow
    participant Supervisor as Team Supervisor
    participant Read as Read Portfolio Agent
    participant PortfolioTool as Portfolio Tools
    participant Search as Search Agent
    participant Tavily as Tavily Search
    participant Writer as Document Writer Agent
    participant Gemini as Google Gemini
    participant File as Reports Folder

    User->>Frontend: Click "Start Analysis"
    Frontend->>API: POST /api/analysis/start
    API->>API: Create job and start background thread
    API-->>Frontend: job_id, status=running
    Frontend-->>User: Show progress

    loop Until analysis completes
        Frontend->>API: GET /api/analysis/status/{job_id}
        API-->>Frontend: progress and agent status
    end

    API->>Graph: Stream initial PortfolioState
    Graph->>Supervisor: START

    Supervisor->>Read: Dispatch Read Portfolio Agent
    Read->>PortfolioTool: load_portfolio_json(path)
    PortfolioTool-->>Read: metadata and normalized assets
    Read->>PortfolioTool: analyze_portfolio_metrics(assets)
    PortfolioTool-->>Read: allocations, sectors, risk flags
    Read-->>Supervisor: portfolio_analysis

    Supervisor->>Search: Dispatch Search Agent
    Search->>Tavily: Search portfolio symbols and sectors
    Tavily-->>Search: answer, results, source URLs
    Search-->>Supervisor: market_research

    Supervisor->>Supervisor: Build writer_brief
    Supervisor->>Writer: Dispatch Document Writer Agent
    Writer->>Gemini: Generate report from writer_brief
    Gemini-->>Writer: Markdown report
    Writer->>File: Write portfolio_report_*.md
    File-->>Writer: report_path
    Writer-->>Supervisor: report_markdown and report_path

    Supervisor-->>Graph: END
    Graph-->>API: Final PortfolioState
    API->>API: Mark job completed

    Frontend->>API: GET /api/analysis/status/{job_id}
    API-->>Frontend: completed job and report filename
    Frontend->>API: GET /api/reports/{filename}
    API-->>Frontend: report sections and URLs
    Frontend-->>User: Display report
```

## Sequence Explanation

1. The React frontend starts an asynchronous analysis job.
2. FastAPI creates the job and starts a background thread.
3. The frontend polls the status endpoint while the workflow runs.
4. LangGraph starts at the Team Supervisor.
5. The supervisor dispatches the Read Portfolio Agent, then the Search Agent.
6. The supervisor combines the portfolio analysis and market research into a
   `writer_brief`.
7. The Document Writer Agent asks Gemini to generate the report.
8. The report is saved to `reports/`, and the completed job is returned to the
   frontend.
