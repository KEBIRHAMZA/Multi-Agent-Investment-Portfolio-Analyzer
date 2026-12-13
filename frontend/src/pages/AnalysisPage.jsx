import {
  AlertCircle,
  ArrowRight,
  Bot,
  CheckCircle2,
  Clock,
  FileText,
  FolderSearch,
  Globe,
  Loader2,
  Play,
} from "lucide-react";

const AGENT_ICONS = {
  team_supervisor: Bot,
  read_portfolio_agent: FolderSearch,
  search_agent: Globe,
  document_writer_agent: FileText,
};

function StatusBadge({ status }) {
  const styles = {
    pending: "border-slate-200 bg-slate-100 text-slate-600",
    running: "border-blue-200 bg-blue-50 text-blue-700",
    completed: "border-emerald-200 bg-emerald-50 text-emerald-700",
    error: "border-rose-200 bg-rose-50 text-rose-700",
  };
  const labels = {
    pending: "Pending",
    running: "Running",
    completed: "Completed",
    error: "Error",
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${
        styles[status] || styles.pending
      }`}
    >
      {status === "running" && <Loader2 className="h-3 w-3 animate-spin" />}
      {status === "completed" && <CheckCircle2 className="h-3 w-3" />}
      {status === "error" && <AlertCircle className="h-3 w-3" />}
      {status === "pending" && <Clock className="h-3 w-3" />}
      {labels[status] || "Pending"}
    </span>
  );
}

export default function AnalysisPage({
  portfolioData,
  analysisJob,
  startingAnalysis,
  analysisError,
  health,
  onStartAnalysis,
  onViewResults,
}) {
  const isRunning = analysisJob?.status === "running" || startingAnalysis;
  const progress = analysisJob?.progress ?? 0;
  const agents = analysisJob?.agents || [];
  const geminiMissing = health && !health.gemini_configured;

  return (
    <div className="space-y-6">
      {/* Control Header */}
      <div className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            AI Portfolio Analysis
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Orchestrates the 4 LangGraph agents on{" "}
            <span className="font-medium text-slate-700">
              {portfolioData?.active_file || "portfolio.json"}
            </span>
            .
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={onStartAnalysis}
            disabled={isRunning || geminiMissing}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
          >
            {isRunning ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Analyzing Portfolio...
              </>
            ) : (
              <>
                <Play className="h-4 w-4" />
                Analyze Portfolio
              </>
            )}
          </button>

          {analysisJob?.status === "completed" && analysisJob?.report_filename && (
            <button
              type="button"
              onClick={() => onViewResults(analysisJob.report_filename)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm font-medium text-emerald-700 hover:bg-emerald-100"
            >
              View Results
              <ArrowRight className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>

      {geminiMissing && (
        <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
          <span>
            <code>GOOGLE_API_KEY</code> is not configured in the backend <code>.env</code> file.
            Add your Gemini API key and restart the backend to run live analysis.
          </span>
        </div>
      )}

      {(analysisError || analysisJob?.error) && (
        <div className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          <span>{analysisError || analysisJob.error}</span>
        </div>
      )}

      {/* Progress Indicator */}
      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex items-center justify-between text-sm">
          <span className="font-medium text-slate-800">
            Workflow Progress
          </span>
          <span className="font-semibold text-blue-700">{progress}%</span>
        </div>
        <div className="mt-2.5 h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
          <div
            className={`h-full rounded-full transition-all duration-300 ${
              analysisJob?.status === "failed"
                ? "bg-rose-500"
                : analysisJob?.status === "completed"
                ? "bg-emerald-500"
                : "bg-blue-600"
            }`}
            style={{ width: `${progress}%` }}
          />
        </div>
        <p className="mt-2 text-xs text-slate-500">
          Status:{" "}
          <span className="font-medium capitalize text-slate-700">
            {analysisJob?.status || "idle"}
          </span>
          {analysisJob?.report_filename && (
            <>
              {" "}
              · Saved report:{" "}
              <span className="font-medium text-slate-700">
                {analysisJob.report_filename}
              </span>
            </>
          )}
        </p>
      </div>

      {/* 4 Agent Status Cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {agents.map((agent, index) => {
          const Icon = AGENT_ICONS[agent.id] || Bot;
          return (
            <div
              key={agent.id}
              className="rounded-xl border border-slate-200 bg-white p-5"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-start gap-3">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-700">
                    <Icon className="h-5 w-5" />
                  </div>
                  <div>
                    <p className="text-xs font-medium text-slate-400">
                      Agent {index + 1}
                    </p>
                    <h3 className="text-base font-semibold text-slate-900">
                      {agent.name}
                    </h3>
                    <p className="text-xs text-slate-500">{agent.role}</p>
                  </div>
                </div>
                <StatusBadge status={agent.status} />
              </div>

              <div className="mt-4 rounded-lg bg-slate-50 p-3 text-xs leading-relaxed text-slate-700">
                {agent.summary}
              </div>
            </div>
          );
        })}
      </div>

      {/* Supervisor Execution Log & Basic Results */}
      {analysisJob?.supervisor_notes?.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h3 className="text-base font-semibold text-slate-900">
            Supervisor Coordination Log
          </h3>
          <ul className="mt-3 space-y-2 text-sm text-slate-600">
            {analysisJob.supervisor_notes.map((note, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-blue-600" />
                <span>{note}</span>
              </li>
            ))}
          </ul>

          {analysisJob?.agent_history?.length > 0 && (
            <div className="mt-4 border-t border-slate-100 pt-3">
              <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
                Collaboration Path
              </p>
              <p className="mt-1 text-xs font-medium text-slate-700">
                {analysisJob.agent_history.join(" -> ")}
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
