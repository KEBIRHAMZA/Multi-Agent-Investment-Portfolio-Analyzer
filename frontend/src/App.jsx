import { useCallback, useEffect, useState } from "react";
import { AlertCircle } from "lucide-react";
import {
  fetchAnalysisStatus,
  fetchHealth,
  fetchLatestAnalysis,
  fetchPortfolio,
  fetchReportDetail,
  fetchReports,
  startAnalysis,
} from "./api/client";
import Navbar from "./components/Navbar";
import AnalysisPage from "./pages/AnalysisPage";
import DashboardPage from "./pages/DashboardPage";
import PortfolioPage from "./pages/PortfolioPage";
import ResultsPage from "./pages/ResultsPage";

export default function App() {
  const [activeTab, setActiveTab] = useState("dashboard");
  const [health, setHealth] = useState(null);
  const [portfolioData, setPortfolioData] = useState(null);
  const [reports, setReports] = useState([]);
  const [selectedReportFilename, setSelectedReportFilename] = useState(null);
  const [reportDetail, setReportDetail] = useState(null);
  const [loadingReport, setLoadingReport] = useState(false);

  const [analysisJob, setAnalysisJob] = useState(null);
  const [startingAnalysis, setStartingAnalysis] = useState(false);
  const [analysisError, setAnalysisError] = useState(null);
  const [globalError, setGlobalError] = useState(null);

  const loadReport = useCallback(async (filename) => {
    if (!filename) {
      setReportDetail(null);
      return;
    }
    setLoadingReport(true);
    try {
      const detail = await fetchReportDetail(filename);
      setSelectedReportFilename(filename);
      setReportDetail(detail);
    } catch {
      setReportDetail(null);
    } finally {
      setLoadingReport(false);
    }
  }, []);

  const refreshInitialData = useCallback(async () => {
    try {
      setGlobalError(null);
      const [healthRes, portfolioRes, reportsRes, latestRes] = await Promise.all([
        fetchHealth(),
        fetchPortfolio(),
        fetchReports(),
        fetchLatestAnalysis(),
      ]);
      setHealth(healthRes);
      setPortfolioData(portfolioRes);
      const reportList = reportsRes.reports || [];
      setReports(reportList);
      setAnalysisJob(latestRes);

      if (reportList.length > 0 && !selectedReportFilename) {
        await loadReport(reportList[0].filename);
      }
    } catch {
      setGlobalError(
        "Unable to connect to the FastAPI backend. Ensure it is running on the configured VITE_API_BASE_URL."
      );
    }
  }, [loadReport, selectedReportFilename]);

  useEffect(() => {
    refreshInitialData();
  }, [refreshInitialData]);

  // Poll running LangGraph analysis job until completion or failure.
  useEffect(() => {
    if (!analysisJob?.job_id || analysisJob.status !== "running") {
      return undefined;
    }

    const timer = setInterval(async () => {
      try {
        const updated = await fetchAnalysisStatus(analysisJob.job_id);
        setAnalysisJob(updated);

        if (updated.status === "completed" || updated.status === "failed") {
          clearInterval(timer);
          const reportsRes = await fetchReports();
          setReports(reportsRes.reports || []);
          if (updated.report_filename) {
            await loadReport(updated.report_filename);
          }
        }
      } catch {
        clearInterval(timer);
      }
    }, 800);

    return () => clearInterval(timer);
  }, [analysisJob?.job_id, analysisJob?.status, loadReport]);

  async function handleStartAnalysis() {
    setStartingAnalysis(true);
    setAnalysisError(null);
    try {
      const job = await startAnalysis();
      setAnalysisJob(job);
    } catch (err) {
      const detail = err.response?.data?.detail || "Failed to start portfolio analysis.";
      setAnalysisError(detail);
    } finally {
      setStartingAnalysis(false);
    }
  }

  async function handleOpenReport(filename) {
    await loadReport(filename);
    setActiveTab("results");
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Navbar activeTab={activeTab} onSelectTab={setActiveTab} health={health} />

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {globalError && (
          <div className="mb-6 flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
            <span>{globalError}</span>
          </div>
        )}

        {activeTab === "dashboard" && (
          <DashboardPage
            portfolioData={portfolioData}
            latestAnalysis={analysisJob}
            reports={reports}
            onNavigate={setActiveTab}
            onOpenReport={handleOpenReport}
          />
        )}

        {activeTab === "portfolio" && (
          <PortfolioPage
            portfolioData={portfolioData}
            onPortfolioUpdated={(updated) => setPortfolioData(updated)}
          />
        )}

        {activeTab === "analysis" && (
          <AnalysisPage
            portfolioData={portfolioData}
            analysisJob={analysisJob}
            startingAnalysis={startingAnalysis}
            analysisError={analysisError}
            health={health}
            onStartAnalysis={handleStartAnalysis}
            onViewResults={handleOpenReport}
          />
        )}

        {activeTab === "results" && (
          <ResultsPage
            reports={reports}
            selectedFilename={selectedReportFilename}
            reportDetail={reportDetail}
            portfolioData={portfolioData}
            loadingReport={loadingReport}
            onSelectReport={loadReport}
          />
        )}
      </main>
    </div>
  );
}
