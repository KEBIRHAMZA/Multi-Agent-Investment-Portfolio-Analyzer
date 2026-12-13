# Architecture Image-Generation Prompt

Use the prompt below with an AI image generator or with an AI assistant that
can generate an architecture image.

```text
Create a clean, professional, high-resolution architecture diagram image for
the "Multi-Agent Investment Portfolio Analyzer" project.

The image must be a single landscape architecture infographic, suitable for a
presentation or README. Use a modern dark navy background, soft rounded boxes,
and clear readable text. Use a consistent color palette:
- Blue for frontend components
- Purple for LangGraph orchestration
- Green for deterministic Python tools
- Orange for external APIs
- Cyan for shared state and data
- Gray for files and storage

Show the following components and labels exactly where possible:

1. USER
2. REACT + VITE FRONTEND
   - Dashboard
   - Portfolio upload
   - Analysis progress
   - Report results
3. FASTAPI BACKEND
   - POST /api/analysis/start
   - Background analysis job
   - GET /api/analysis/status/{job_id}
   - Report endpoints
4. LANGGRAPH WORKFLOW
   - START
   - TEAM SUPERVISOR
   - READ PORTFOLIO AGENT
   - SEARCH AGENT
   - DOCUMENT WRITER AGENT
   - END
5. SHARED PORTFOLIOSTATE
   - portfolio_path
   - portfolio_analysis
   - market_research
   - writer_brief
   - report_path
   - error
6. PORTFOLIO TOOLS
   - load_portfolio_json()
   - analyze_portfolio_metrics()
7. SEARCH TOOLS
   - build_market_search_query()
   - run_market_search()
8. GOOGLE GEMINI
9. TAVILY SEARCH
10. PORTFOLIO.JSON
11. GENERATED MARKDOWN REPORTS

Draw the main workflow as a clear numbered flow:

START
-> TEAM SUPERVISOR
-> READ PORTFOLIO AGENT
-> TEAM SUPERVISOR
-> SEARCH AGENT
-> TEAM SUPERVISOR
-> DOCUMENT WRITER AGENT
-> TEAM SUPERVISOR
-> END

Also show these data flows:

- USER -> REACT + VITE FRONTEND
- REACT + VITE FRONTEND -> FASTAPI BACKEND via HTTP
- FASTAPI BACKEND -> LANGGRAPH WORKFLOW
- READ PORTFOLIO AGENT -> PORTFOLIO TOOLS -> PORTFOLIO.JSON
- PORTFOLIO TOOLS -> portfolio_analysis -> SHARED PORTFOLIOSTATE
- SEARCH AGENT -> SEARCH TOOLS -> TAVILY SEARCH
- TAVILY SEARCH -> market_research -> SHARED PORTFOLIOSTATE
- TEAM SUPERVISOR -> writer_brief -> DOCUMENT WRITER AGENT
- DOCUMENT WRITER AGENT -> GOOGLE GEMINI
- GOOGLE GEMINI -> generated Markdown report
- GENERATED MARKDOWN REPORT -> reports/ folder
- FASTAPI BACKEND -> frontend status polling and report display

Visual requirements:
- Make the diagram easy to understand for a beginner.
- Use large, readable typography.
- Use arrows with short labels explaining the data that moves.
- Clearly separate these zones:
  - User interface
  - Backend and API
  - LangGraph orchestration
  - Deterministic Python tools
  - External services
  - Files and storage
- Use icons or simple symbols for a browser, server, graph, database/file,
  search, AI model, and report document.
- Keep all text in English.
- Do not invent extra components or services.
- Do not add long paragraphs inside the image.
- Do not use tiny text or overlapping arrows.
- Keep the main LangGraph flow visually dominant.
- Add a small title at the top:
  "Multi-Agent Investment Portfolio Analyzer - Architecture"
- Add a small footer:
  "React + Vite | FastAPI | LangGraph | Python | Gemini | Tavily"

Output:
- One single architecture diagram image
- Landscape orientation
- 16:9 aspect ratio
- High resolution
- No extra surrounding text or decorative screenshots
```

## Expected Result

The generated image should visually explain the complete project architecture,
with the LangGraph supervisor/agent workflow as the central focus.
