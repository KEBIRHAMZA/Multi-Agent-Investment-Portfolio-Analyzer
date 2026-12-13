import axios from "axios";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

export async function fetchHealth() {
  const { data } = await apiClient.get("/api/health");
  return data;
}

export async function fetchPortfolio() {
  const { data } = await apiClient.get("/api/portfolio");
  return data;
}

export async function uploadPortfolioFile(file) {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await apiClient.post("/api/portfolio/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function resetPortfolio() {
  const { data } = await apiClient.post("/api/portfolio/reset");
  return data;
}

export async function startAnalysis() {
  const { data } = await apiClient.post("/api/analysis/start");
  return data;
}

export async function fetchLatestAnalysis() {
  const { data } = await apiClient.get("/api/analysis/latest");
  return data;
}

export async function fetchAnalysisStatus(jobId) {
  const { data } = await apiClient.get(`/api/analysis/status/${jobId}`);
  return data;
}

export async function fetchReports() {
  const { data } = await apiClient.get("/api/reports");
  return data;
}

export async function fetchReportDetail(filename) {
  const { data } = await apiClient.get(`/api/reports/${encodeURIComponent(filename)}`);
  return data;
}

export function getReportDownloadUrl(filename) {
  return `${API_BASE_URL}/api/reports/${encodeURIComponent(filename)}/download`;
}
