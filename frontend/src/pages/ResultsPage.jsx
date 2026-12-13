import { useState } from "react";
import {
  AlertTriangle,
  Code2,
  Download,
  ExternalLink,
  FileText,
  LayoutList,
} from "lucide-react";
import MarkdownContent from "../components/MarkdownContent";
import { getReportDownloadUrl } from "../api/client";

const SECTION_CARDS = [
  { key: "portfolio_overview", title: "Portfolio Overview" },
  { key: "market_landscape", title: "Market Landscape" },
  { key: "investment_strategy", title: "Investment Strategy" },
  { key: "performance_analysis", title: "Performance Analysis" },
  { key: "recommendations", title: "Recommendations" },
  { key: "conclusion", title: "Conclusion" },
];

export default function ResultsPage({
  reports,
  selectedFilename,
  reportDetail,
  portfolioData,
  loadingReport,
  onSelectReport,
}) {
  const [viewMode, setViewMode] = useState("structured");

  const sections = reportDetail?.sections || {};
  const urls = reportDetail?.urls || [];
  const riskFlags = portfolioData?.analysis?.risk_flags || [];

  return (
    <div className="space-y-6">
      {/* Controls Bar */}
      <div className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 lg:flex-row lg:items-center">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            Analysis Results & Report
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Inspect structured investment insights, risk analysis, references, and download the Markdown report.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {reports.length > 0 && (
            <select
              value={selectedFilename || ""}
              onChange={(e) => onSelectReport(e.target.value)}
              aria-label="Select Report"
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800 focus:border-blue-500 focus:outline-none"
            >
              {reports.map((item) => (
                <option key={item.filename} value={item.filename}>
                  {item.filename}
                </option>
              ))}
            </select>
          )}

          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5">
            <button
              type="button"
              onClick={() => setViewMode("structured")}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium ${
                viewMode === "structured"
                  ? "bg-white text-slate-900 shadow-2xs"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              <LayoutList className="h-3.5 w-3.5" />
              Structured
            </button>
            <button
              type="button"
              onClick={() => setViewMode("raw")}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium ${
                viewMode === "raw"
                  ? "bg-white text-slate-900 shadow-2xs"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              <Code2 className="h-3.5 w-3.5" />
              Raw Markdown
            </button>
          </div>

          {selectedFilename && (
            <a
              href={getReportDownloadUrl(selectedFilename)}
              download={selectedFilename}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
            >
              <Download className="h-4 w-4" />
              Download .md
            </a>
          )}
        </div>
      </div>

      {loadingReport ? (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
          Loading report...
        </div>
      ) : !reportDetail ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
          <FileText className="mx-auto h-8 w-8 text-slate-400" />
          <p className="mt-2 text-sm font-medium text-slate-700">
            No generated report selected
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Run the multi-agent workflow in the AI Analysis tab to create your first Markdown report.
          </p>
        </div>
      ) : viewMode === "raw" ? (
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="mb-3 flex items-center justify-between border-b border-slate-100 pb-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              {reportDetail.filename}
            </span>
          </div>
          <pre className="overflow-x-auto whitespace-pre-wrap rounded-lg bg-slate-900 p-4 font-mono text-xs leading-relaxed text-slate-100">
            {reportDetail.content}
          </pre>
        </div>
      ) : (
        <div className="space-y-5">
          {/* Structured Section Cards */}
          {SECTION_CARDS.map((card) => (
            <section
              key={card.key}
              className="rounded-xl border border-slate-200 bg-white p-5"
            >
              <h3 className="mb-3 border-b border-slate-100 pb-2 text-base font-semibold text-slate-900">
                {card.title}
              </h3>
              <MarkdownContent content={sections[card.key]} />
            </section>
          ))}

          {/* Explicit Risk Analysis Panel (Deterministic Flags + Summary) */}
          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <h3 className="mb-3 border-b border-slate-100 pb-2 text-base font-semibold text-slate-900">
              Risk Analysis Summary
            </h3>
            <p className="text-sm text-slate-600">
              {portfolioData?.analysis?.diversification_summary ||
                "Deterministic concentration checks from Read Portfolio Agent."}
            </p>
            {riskFlags.length > 0 ? (
              <ul className="mt-3 space-y-2">
                {riskFlags.map((flag, idx) => (
                  <li
                    key={idx}
                    className="flex items-start gap-2.5 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900"
                  >
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                    <span>{flag}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-2 text-sm text-emerald-700">
                No concentration risk thresholds were exceeded.
              </p>
            )}
          </section>

          {/* References & Source URLs */}
          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <h3 className="mb-3 border-b border-slate-100 pb-2 text-base font-semibold text-slate-900">
              References & Source URLs
            </h3>
            <MarkdownContent content={sections.references} />

            {urls.length > 0 && (
              <div className="mt-4 border-t border-slate-100 pt-3">
                <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Direct Source Links
                </p>
                <div className="flex flex-wrap gap-2">
                  {urls.map((url) => (
                    <a
                      key={url}
                      href={url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-blue-700 hover:bg-blue-50"
                    >
                      <span className="max-w-xs truncate">{url}</span>
                      <ExternalLink className="h-3 w-3 shrink-0" />
                    </a>
                  ))}
                </div>
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
