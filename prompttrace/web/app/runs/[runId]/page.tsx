"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Receipt, API_URL } from "@/lib/api";

export default function RunPage() {
  const params = useParams();
  const runId = params.runId as string;
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showHashes, setShowHashes] = useState(false);

  useEffect(() => {
    async function loadReceipt() {
      try {
        const response = await fetch(`${API_URL}/runs/${runId}/receipt`);
        if (!response.ok) {
          throw new Error("Receipt not found");
        }
        const data = await response.json();
        setReceipt(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load receipt");
      } finally {
        setLoading(false);
      }
    }

    loadReceipt();
  }, [runId]);

  const downloadFile = (filename: string) => {
    window.open(`${API_URL}/runs/${runId}/artifacts/${filename}`, "_blank");
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-gray-600">Loading receipt...</div>
      </div>
    );
  }

  if (error || !receipt) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-red-600">Error: {error || "Receipt not found"}</div>
      </div>
    );
  }

  const duration = (
    new Date(receipt.finished_at).getTime() -
    new Date(receipt.started_at).getTime()
  ) / 1000;

  const passed = receipt.results.hidden_tests.passed;
  const score = receipt.results.score.total;

  return (
    <div className="min-h-screen bg-gray-50 py-12 px-4">
      <div className="max-w-3xl mx-auto">
        {/* Share Card */}
        <div className="bg-white rounded-lg shadow-lg p-8 mb-6">
          {/* Header */}
          <div className="border-b pb-4 mb-6">
            <h1 className="text-3xl font-bold text-gray-900 mb-2">
              AI Work Proof
            </h1>
            <p className="text-gray-600">Challenge: {receipt.challenge_id}</p>
            <p className="text-sm text-gray-500">Run ID: {receipt.run_id}</p>
          </div>

          {/* Results Summary */}
          <div className="grid grid-cols-2 gap-6 mb-6">
            <div>
              <h2 className="text-sm font-semibold text-gray-600 mb-2">Status</h2>
              <div className={`text-2xl font-bold ${passed ? "text-green-600" : "text-red-600"}`}>
                {passed ? "✓ PASSED" : "✗ FAILED"}
              </div>
            </div>
            <div>
              <h2 className="text-sm font-semibold text-gray-600 mb-2">Score</h2>
              <div className="text-2xl font-bold text-gray-900">{score.toFixed(0)} / 100</div>
            </div>
            <div>
              <h2 className="text-sm font-semibold text-gray-600 mb-2">User</h2>
              <div className="text-lg text-gray-900">{receipt.user_handle}</div>
            </div>
            <div>
              <h2 className="text-sm font-semibold text-gray-600 mb-2">Duration</h2>
              <div className="text-lg text-gray-900">{duration.toFixed(2)}s</div>
            </div>
          </div>

          {/* Test Results */}
          <div className="border-t pt-6 mb-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Test Results</h2>
            <div className="space-y-3">
              <div className="flex justify-between items-center bg-gray-50 p-3 rounded">
                <span className="font-medium">Public Tests</span>
                <span className={receipt.results.public_tests.passed ? "text-green-600" : "text-red-600"}>
                  {receipt.results.public_tests.passed ? "✓ Passed" : "✗ Failed"}
                </span>
              </div>
              <div className="flex justify-between items-center bg-gray-50 p-3 rounded">
                <span className="font-medium">Hidden Tests</span>
                <span className={receipt.results.hidden_tests.passed ? "text-green-600" : "text-red-600"}>
                  {receipt.results.hidden_tests.passed ? "✓ Passed" : "✗ Failed"}
                </span>
              </div>
              {receipt.results.lint && (
                <div className="flex justify-between items-center bg-gray-50 p-3 rounded">
                  <span className="font-medium">Lint</span>
                  <span className={receipt.results.lint.passed ? "text-green-600" : "text-red-600"}>
                    {receipt.results.lint.passed ? "✓ Passed" : "✗ Failed"}
                  </span>
                </div>
              )}
            </div>
          </div>

          {/* Timestamp */}
          <div className="border-t pt-4 text-sm text-gray-500">
            <p>Started: {new Date(receipt.started_at).toLocaleString()}</p>
            <p>Finished: {new Date(receipt.finished_at).toLocaleString()}</p>
          </div>

          {/* Cryptographic Verification */}
          <div className="border-t pt-6 mt-6">
            <button
              onClick={() => setShowHashes(!showHashes)}
              className="text-sm font-medium text-blue-600 hover:text-blue-700 mb-2"
            >
              {showHashes ? "▼" : "▶"} Cryptographic Hashes & Signature
            </button>
            {showHashes && (
              <div className="mt-3 space-y-2 text-xs font-mono bg-gray-50 p-4 rounded">
                <div>
                  <span className="text-gray-600">Message SHA256:</span>
                  <div className="break-all text-gray-900">{receipt.signature.message_sha256}</div>
                </div>
                <div>
                  <span className="text-gray-600">Events SHA256:</span>
                  <div className="break-all text-gray-900">{receipt.trace_hashes.events_sha256}</div>
                </div>
                <div>
                  <span className="text-gray-600">Final ZIP SHA256:</span>
                  <div className="break-all text-gray-900">{receipt.artifacts_hashes.final_zip_sha256}</div>
                </div>
                <div>
                  <span className="text-gray-600">Public Key:</span>
                  <div className="break-all text-gray-900">{receipt.signature.public_key}</div>
                </div>
                <div>
                  <span className="text-gray-600">Signature:</span>
                  <div className="break-all text-gray-900">{receipt.signature.signature}</div>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Download Buttons */}
        <div className="flex gap-4">
          <button
            onClick={() => downloadFile("receipt.json")}
            className="flex-1 bg-blue-600 hover:bg-blue-700 text-white font-medium py-3 px-6 rounded-lg transition-colors"
          >
            Download Receipt JSON
          </button>
          <button
            onClick={() => downloadFile("final.zip")}
            className="flex-1 bg-green-600 hover:bg-green-700 text-white font-medium py-3 px-6 rounded-lg transition-colors"
          >
            Download Final Code
          </button>
        </div>

        {/* Footer */}
        <div className="mt-8 text-center text-sm text-gray-500">
          Powered by PromptTrace - AI Work Proof System
        </div>
      </div>
    </div>
  );
}
