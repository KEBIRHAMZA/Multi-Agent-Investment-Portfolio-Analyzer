import { useState } from "react";
import { AlertCircle, CheckCircle2, RotateCcw, Upload } from "lucide-react";
import { resetPortfolio, uploadPortfolioFile } from "../api/client";

const REQUIRED_FIELDS = [
  "symbol",
  "sector",
  "quantity",
  "purchase_price",
  "total_invested",
  "purchase_date",
];

function validatePortfolioJsonClient(text) {
  let parsed;
  try {
    parsed = JSON.parse(text);
  } catch (err) {
    return { valid: false, error: `Invalid JSON syntax: ${err.message}` };
  }

  const assets = Array.isArray(parsed) ? parsed : parsed?.assets;
  if (!Array.isArray(assets) || assets.length === 0) {
    return {
      valid: false,
      error: "JSON must be an array of assets or an object with a non-empty 'assets' array.",
    };
  }

  for (let i = 0; i < assets.length; i += 1) {
    const item = assets[i];
    if (!item || typeof item !== "object") {
      return { valid: false, error: `Asset at index ${i} must be an object.` };
    }
    const missing = REQUIRED_FIELDS.filter((field) => !(field in item));
    if (missing.length > 0) {
      return {
        valid: false,
        error: `Asset at index ${i} is missing required field(s): ${missing.join(", ")}`,
      };
    }
    if (
      Number.isNaN(Number(item.quantity)) ||
      Number.isNaN(Number(item.purchase_price)) ||
      Number.isNaN(Number(item.total_invested))
    ) {
      return {
        valid: false,
        error: `Asset '${item.symbol}' has non-numeric quantity, purchase_price, or total_invested.`,
      };
    }
  }

  return { valid: true, assetCount: assets.length };
}

function formatCurrency(value, currency = "USD") {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    maximumFractionDigits: 2,
  }).format(Number(value || 0));
}

export default function PortfolioPage({ portfolioData, onPortfolioUpdated }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [validation, setValidation] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [feedback, setFeedback] = useState(null);

  const analysis = portfolioData?.analysis;
  const metadata = portfolioData?.metadata;
  const assets = analysis?.assets || [];
  const currency = metadata?.currency || "USD";

  async function handleFileSelect(event) {
    const file = event.target.files?.[0];
    setFeedback(null);
    if (!file) {
      setSelectedFile(null);
      setValidation(null);
      return;
    }

    setSelectedFile(file);
    try {
      const content = await file.text();
      const result = validatePortfolioJsonClient(content);
      setValidation(result);
    } catch {
      setValidation({ valid: false, error: "Unable to read the selected file." });
    }
  }

  async function handleUploadSubmit(event) {
    event.preventDefault();
    if (!selectedFile || !validation?.valid) return;

    setUploading(true);
    setFeedback(null);
    try {
      const updated = await uploadPortfolioFile(selectedFile);
      onPortfolioUpdated(updated);
      setFeedback({ type: "success", message: updated.message });
      setSelectedFile(null);
      setValidation(null);
    } catch (err) {
      const detail = err.response?.data?.detail || "Failed to upload portfolio JSON.";
      setFeedback({ type: "error", message: detail });
    } finally {
      setUploading(false);
    }
  }

  async function handleResetToSample() {
    setUploading(true);
    setFeedback(null);
    try {
      const updated = await resetPortfolio();
      onPortfolioUpdated(updated);
      setFeedback({ type: "success", message: updated.message });
    } catch (err) {
      const detail = err.response?.data?.detail || "Failed to reset portfolio.";
      setFeedback({ type: "error", message: detail });
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="space-y-6">
      {/* Upload Card */}
      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">
              Portfolio Management
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Upload a portfolio JSON file for validation and analysis, or inspect the active holdings below.
            </p>
          </div>
          {portfolioData?.is_custom_upload && (
            <button
              type="button"
              onClick={handleResetToSample}
              disabled={uploading}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              <RotateCcw className="h-4 w-4" />
              Use Sample Portfolio
            </button>
          )}
        </div>

        <form onSubmit={handleUploadSubmit} className="mt-5 space-y-4">
          <div className="flex flex-col gap-3 rounded-xl border border-dashed border-slate-300 bg-slate-50 p-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <label
                htmlFor="portfolio-json-input"
                className="block text-sm font-medium text-slate-800"
              >
                Select Portfolio JSON File
              </label>
              <p className="mt-0.5 text-xs text-slate-500">
                Required asset fields: symbol, sector, quantity, purchase_price, total_invested, purchase_date
              </p>
              <input
                id="portfolio-json-input"
                type="file"
                accept=".json,application/json"
                onChange={handleFileSelect}
                className="mt-2 block w-full text-xs text-slate-600 file:mr-3 file:rounded-md file:border-0 file:bg-blue-50 file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-blue-700 hover:file:bg-blue-100"
              />
            </div>

            <button
              type="submit"
              disabled={!selectedFile || !validation?.valid || uploading}
              className="inline-flex shrink-0 items-center justify-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
            >
              <Upload className="h-4 w-4" />
              {uploading ? "Uploading..." : "Upload & Activate"}
            </button>
          </div>

          {validation && (
            <div
              className={`flex items-start gap-2.5 rounded-lg border p-3 text-sm ${
                validation.valid
                  ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                  : "border-rose-200 bg-rose-50 text-rose-800"
              }`}
            >
              {validation.valid ? (
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
              ) : (
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
              )}
              <span>
                {validation.valid
                  ? `JSON validated successfully (${validation.assetCount} assets detected). Ready to submit.`
                  : validation.error}
              </span>
            </div>
          )}

          {feedback && (
            <div
              className={`flex items-start gap-2.5 rounded-lg border p-3 text-sm ${
                feedback.type === "success"
                  ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                  : "border-rose-200 bg-rose-50 text-rose-800"
              }`}
            >
              {feedback.type === "success" ? (
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
              ) : (
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
              )}
              <span>{feedback.message}</span>
            </div>
          )}
        </form>
      </div>

      {/* Holdings Table */}
      <div className="rounded-xl border border-slate-200 bg-white">
        <div className="flex flex-col justify-between gap-2 border-b border-slate-200 p-5 sm:flex-row sm:items-center">
          <div>
            <h3 className="text-base font-semibold text-slate-900">
              Active Portfolio Holdings
            </h3>
            <p className="text-xs text-slate-500">
              {metadata?.portfolio_name} · Total Invested:{" "}
              <span className="font-semibold text-slate-800">
                {formatCurrency(analysis?.total_invested, currency)}
              </span>
            </p>
          </div>
          <span className="w-fit rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700">
            {assets.length} Assets · {analysis?.sector_count ?? 0} Sectors
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-5 py-3">Symbol</th>
                <th className="px-5 py-3">Sector</th>
                <th className="px-5 py-3 text-right">Quantity</th>
                <th className="px-5 py-3 text-right">Purchase Price</th>
                <th className="px-5 py-3 text-right">Total Invested</th>
                <th className="px-5 py-3 text-right">Allocation</th>
                <th className="px-5 py-3">Purchase Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {assets.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-5 py-8 text-center text-slate-500">
                    No holdings loaded.
                  </td>
                </tr>
              ) : (
                assets.map((asset) => (
                  <tr key={`${asset.symbol}-${asset.purchase_date}`} className="hover:bg-slate-50">
                    <td className="whitespace-nowrap px-5 py-3.5 font-semibold text-slate-900">
                      {asset.symbol}
                    </td>
                    <td className="whitespace-nowrap px-5 py-3.5">
                      <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
                        {asset.sector}
                      </span>
                    </td>
                    <td className="whitespace-nowrap px-5 py-3.5 text-right text-slate-700">
                      {asset.quantity}
                    </td>
                    <td className="whitespace-nowrap px-5 py-3.5 text-right text-slate-700">
                      {formatCurrency(asset.purchase_price, currency)}
                    </td>
                    <td className="whitespace-nowrap px-5 py-3.5 text-right font-medium text-slate-900">
                      {formatCurrency(asset.total_invested, currency)}
                    </td>
                    <td className="whitespace-nowrap px-5 py-3.5 text-right">
                      <span className="font-medium text-blue-700">
                        {asset.allocation_pct}%
                      </span>
                    </td>
                    <td className="whitespace-nowrap px-5 py-3.5 text-slate-500">
                      {asset.purchase_date}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
