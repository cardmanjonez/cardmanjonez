"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { API_URL } from "@/lib/api";

export default function Home() {
  const router = useRouter();
  const [runId, setRunId] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const viewReceipt = () => {
    if (runId.trim()) {
      router.push(`/runs/${runId.trim()}`);
    }
  };

  const runDemo = async () => {
    setLoading(true);
    setError("");

    try {
      const response = await fetch(`${API_URL}/runs`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          challenge_id: "bug-hunt-001",
          user_handle: "demo_user",
        }),
      });

      if (!response.ok) {
        throw new Error("Failed to start run");
      }

      const data = await response.json();
      router.push(`/runs/${data.run_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "An error occurred");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center p-4">
      <div className="max-w-2xl w-full">
        <div className="bg-white rounded-2xl shadow-xl p-8">
          <h1 className="text-4xl font-bold text-gray-900 mb-2">PromptTrace</h1>
          <p className="text-gray-600 mb-8">
            AI Work Proof System - Cryptographically signed coding challenge receipts
          </p>

          <div className="space-y-6">
            {/* View Receipt Section */}
            <div className="border-b pb-6">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">View Receipt</h2>
              <div className="flex gap-2">
                <input
                  type="text"
                  placeholder="Enter run ID"
                  value={runId}
                  onChange={(e) => setRunId(e.target.value)}
                  onKeyPress={(e) => e.key === "Enter" && viewReceipt()}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
                <button
                  onClick={viewReceipt}
                  disabled={!runId.trim()}
                  className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-medium py-2 px-6 rounded-lg transition-colors"
                >
                  View
                </button>
              </div>
            </div>

            {/* Run Demo Section */}
            <div>
              <h2 className="text-xl font-semibold text-gray-900 mb-4">Try Demo</h2>
              <p className="text-gray-600 mb-4">
                Run the "bug-hunt-001" challenge to see PromptTrace in action.
                This will execute tests and generate a cryptographically signed receipt.
              </p>
              <button
                onClick={runDemo}
                disabled={loading}
                className="w-full bg-green-600 hover:bg-green-700 disabled:bg-gray-400 text-white font-medium py-3 px-6 rounded-lg transition-colors"
              >
                {loading ? "Running Challenge..." : "Run Demo Challenge"}
              </button>
              {error && (
                <div className="mt-4 p-4 bg-red-50 text-red-700 rounded-lg">
                  Error: {error}
                </div>
              )}
            </div>
          </div>

          {/* Features */}
          <div className="mt-8 pt-6 border-t">
            <h3 className="font-semibold text-gray-900 mb-3">Features</h3>
            <ul className="space-y-2 text-sm text-gray-600">
              <li>✓ Cryptographically signed receipts (Ed25519)</li>
              <li>✓ Deterministic artifact hashing (SHA256)</li>
              <li>✓ Trace event capture (JSONL)</li>
              <li>✓ Public + hidden test execution</li>
              <li>✓ Code linting support</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
