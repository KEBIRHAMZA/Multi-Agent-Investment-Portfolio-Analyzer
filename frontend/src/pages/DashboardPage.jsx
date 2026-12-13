import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Clock,
  DollarSign,
  FileText,
  Layers,
  PieChart as PieIcon,
  ShieldCheck,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import StatCard from "../components/StatCard";

const CHART_COLORS = [
  "#2563EB",
  "#0EA5E9",
  "#10B981",
  "#6366F1",
  "#F59E0B",
  "#64748B",
];

function formatCurrency(value, currency = "USD") {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    maximumFractionDigits: 2,
  }).format(Number(value || 0));
}

export default function DashboardPage({
  portfolioData,
  latestAnalysis,
  reports,
  onNavigate,
  onOpenReport,
}) {
  const analysis = portfolioData?.analysis;
  const metadata = portfolioData?.metadata;
  const currency = metadata?.currency || "USD";
  const assets = analysis?.assets || [];
  const sectors = analysis?.sector_allocation || [];
  const riskFlags = analysis?.risk_flags || [];

  const latestStatusLabel =
    latestAnalysis?.status === "running"
      ? "Running"
      : latestAnalysis?.status === "completed"
      ? "Completed"
      : latestAnalysis?.status === "failed"
      ? "Failed"
      : reports.length > 0
      ? "Report Ready"
      : "Not Run Yet";

  const diversificationLabel =
    riskFlags.length === 0 ? "Balanced" : `${riskFlags.length} Risk Flag${riskFlags.length > 1 ? "s" : ""}`;

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-lg font-semibold text-slate-900">
              {metadata?.portfolio_name || "Investment Portfolio Overview"}
            </h2>
            {metadata?.is_sample_data && (
              <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-medium text-blue-700">
                Sample Data
              </span>
            )}
          </div>
          <p className="mt-1 text-sm text-slate-500">
            Active file: <span className="font-medium text-slate-700">{portfolioData?.active_file || "portfolio.json"}</span>
            {analysis?.purchase_date_range && (
              <>
                {" "}
                · Purchases from {analysis.purchase_date_range.earliest} to{" "}
                {analysis.purchase_date_range.latest}
              </>
            )}
          </p>
        </div>

        <div className="flex flex-wrap gap-2.5">
          <button
            type="button"
            onClick={() => onNavigate("portfolio")}
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Manage Portfolio
          </button>
          <button
            type="button"
            onClick={() => onNavigate("analysis")}
            className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            Run AI Analysis
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <StatCard
          title="Total Invested"
          value={formatCurrency(analysis?.total_invested, currency)}
          subtitle="Historical cost basis"
          icon={DollarSign}
          tone="blue"
        />
        <StatCard
          title="Total Assets"
          value={analysis?.asset_count ?? 0}
          subtitle={
            analysis?.top_holding
              ? `Top: ${analysis.top_holding.symbol} (${analysis.top_holding.allocation_pct}%)`
              : "No holdings"
          }
          icon={PieIcon}
          tone="slate"
        />
        <StatCard
          title="Sectors"
          value={analysis?.sector_count ?? 0}
          subtitle={
            analysis?.top_sector
              ? `Top: ${analysis.top_sector.sector} (${analysis.top_sector.allocation_pct}%)`
              : "No sectors"
          }
          icon={Layers}
          tone="blue"
        />
        <StatCard
          title="Diversification"
          value={diversificationLabel}
          subtitle={
            riskFlags.length === 0
              ? "Within concentration thresholds"
              : "Review concentration notices"
          }
          icon={riskFlags.length === 0 ? ShieldCheck : AlertTriangle}
          tone={riskFlags.length === 0 ? "emerald" : "amber"}
        />
        <StatCard
          title="Analysis Status"
          value={latestStatusLabel}
          subtitle={
            reports[0]
              ? `Latest: ${reports[0].filename}`
              : "Start workflow in AI Analysis"
          }
          icon={latestStatusLabel === "Running" ? Clock : CheckCircle2}
          tone={latestStatusLabel === "Failed" ? "amber" : "emerald"}
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Portfolio Allocation Pie Chart */}
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="mb-4">
            <h3 className="text-base font-semibold text-slate-900">
              Portfolio Allocation by Asset
            </h3>
            <p className="text-xs text-slate-500">
              Percentage of total invested capital per holding
            </p>
          </div>
          {assets.length > 0 ? (
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={assets}
                    dataKey="allocation_pct"
                    nameKey="symbol"
                    cx="50%"
                    cy="50%"
                    innerRadius={58}
                    outerRadius={95}
                    paddingAngle={2}
                  >
                    {assets.map((entry, idx) => (
                      <Cell
                        key={entry.symbol}
                        fill={CHART_COLORS[idx % CHART_COLORS.length]}
                      />
                    ))}
                  </Pie>
                  <Tooltip
                    formatter={(value, _name, item) => [
                      `${value}% (${formatCurrency(item.payload.total_invested, currency)})`,
                      item.payload.symbol,
                    ]}
                  />
                  <Legend verticalAlign="bottom" height={36} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="py-12 text-center text-sm text-slate-500">
              No asset data available.
            </p>
          )}
        </div>

        {/* Sector Distribution Bar Chart */}
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="mb-4">
            <h3 className="text-base font-semibold text-slate-900">
              Assets Distribution by Sector
            </h3>
            <p className="text-xs text-slate-500">
              Capital allocation (%) across represented sectors
            </p>
          </div>
          {sectors.length > 0 ? (
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={sectors}
                  margin={{ top: 10, right: 16, left: 0, bottom: 20 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis
                    dataKey="sector"
                    tick={{ fontSize: 11, fill: "#475569" }}
                    interval={0}
                    angle={-12}
                    textAnchor="end"
                    height={48}
                  />
                  <YAxis
                    tick={{ fontSize: 11, fill: "#475569" }}
                    unit="%"
                  />
                  <Tooltip
                    formatter={(value, _name, item) => [
                      `${value}% (${formatCurrency(item.payload.total_invested, currency)}, ${item.payload.asset_count} asset${item.payload.asset_count > 1 ? "s" : ""})`,
                      "Allocation",
                    ]}
                  />
                  <Bar dataKey="allocation_pct" radius={[6, 6, 0, 0]} fill="#2563EB" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="py-12 text-center text-sm text-slate-500">
              No sector data available.
            </p>
          )}
        </div>
      </div>

      {/* Diversification Summary & Recent History */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Diversification & Risk Summary */}
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h3 className="text-base font-semibold text-slate-900">
            Diversification & Concentration Notes
          </h3>
          <p className="mt-1 text-sm text-slate-600">
            {analysis?.diversification_summary || "No diversification summary available."}
          </p>

          <div className="mt-4 space-y-2.5">
            {riskFlags.length === 0 ? (
              <div className="flex items-start gap-2.5 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">
                <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" />
                <span>No concentration warnings detected under standard thresholds.</span>
              </div>
            ) : (
              riskFlags.map((flag, idx) => (
                <div
                  key={idx}
                  className="flex items-start gap-2.5 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900"
                >
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                  <span>{flag}</span>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Recent Analysis History */}
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-semibold text-slate-900">
                Recent Analysis Reports
              </h3>
              <p className="text-xs text-slate-500">
                Generated Markdown reports stored in reports/
              </p>
            </div>
            {reports.length > 0 && (
              <button
                type="button"
                onClick={() => onNavigate("results")}
                className="text-xs font-medium text-blue-600 hover:text-blue-700"
              >
                View All
              </button>
            )}
          </div>

          <div className="mt-4 space-y-2.5">
            {reports.length === 0 ? (
              <div className="rounded-lg border border-dashed border-slate-200 p-6 text-center text-sm text-slate-500">
                No analysis reports generated yet. Run an analysis in the AI Analysis tab.
              </div>
            ) : (
              reports.slice(0, 5).map((report) => (
                <div
                  key={report.filename}
                  className="flex items-center justify-between gap-3 rounded-lg border border-slate-200 px-3.5 py-2.5"
                >
                  <div className="flex min-w-0 items-center gap-2.5">
                    <FileText className="h-4 w-4 shrink-0 text-blue-600" />
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-slate-800">
                        {report.filename}
                      </p>
                      <p className="text-xs text-slate-500">
                        {new Date(report.created_at).toLocaleString()}
                      </p>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => onOpenReport(report.filename)}
                    className="shrink-0 rounded-md border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
                  >
                    Open
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
