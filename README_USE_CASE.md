# Principal Use Case Diagram

This README contains Mermaid code for the principal use case of the application.
Paste the code below into a Mermaid-compatible renderer, such as GitHub,
VS Code with Mermaid support, or Mermaid Live Editor.

```mermaid
flowchart LR
    User(("User"))

    subgraph Analyzer["Multi-Agent Portfolio Analyzer"]
        UC1(["Analyze portfolio"])
        UC2(["Upload portfolio JSON"])
        UC3(["Use default portfolio"])
        UC4(["View analysis progress"])
        UC5(["Generate Markdown report"])
        UC6(["View report and source URLs"])
        UC7(["Download report"])
    end

    User --> UC1
    User --> UC2
    User --> UC3
    User --> UC4
    User --> UC6
    User --> UC7

    UC1 --> UC5
    UC2 -. "provides input" .-> UC1
    UC3 -. "provides input" .-> UC1
    UC1 -. "updates" .-> UC4
    UC5 -. "produces" .-> UC6
    UC6 -. "can be downloaded" .-> UC7
```

## Principal Use Case

**Name:** Analyze an investment portfolio and generate a report.

**Actor:** User.

**Main flow:**

1. The user opens the React frontend.
2. The user uploads a portfolio JSON file or uses the default portfolio.
3. The user starts the analysis.
4. The frontend polls the FastAPI backend for agent progress.
5. The backend runs the LangGraph workflow.
6. The system calculates portfolio metrics, retrieves market context, and asks
   Gemini to synthesize a Markdown report.
7. The user views the completed report and source URLs.
8. The user can download the report.
