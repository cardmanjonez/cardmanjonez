export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface Receipt {
  receipt_version: string;
  run_id: string;
  challenge_id: string;
  user_handle: string;
  started_at: string;
  finished_at: string;
  environment: {
    runner_version: string;
    sandbox: string;
  };
  constraints: {
    network: boolean;
    max_cpu_seconds: number | null;
    max_memory_mb: number | null;
  };
  results: {
    public_tests: {
      exit_code: number;
      duration_seconds: number;
      passed: boolean;
    };
    hidden_tests: {
      exit_code: number;
      duration_seconds: number;
      passed: boolean;
    };
    lint?: {
      exit_code: number;
      duration_seconds: number;
      passed: boolean;
    };
    score: {
      correctness: number;
      style: number;
      total: number;
    };
  };
  trace_hashes: {
    events_sha256: string;
  };
  artifacts_hashes: {
    final_zip_sha256: string;
  };
  signature: {
    algorithm: string;
    public_key: string;
    signature: string;
    message_sha256: string;
  };
}

export async function fetchReceipt(runId: string): Promise<Receipt> {
  const response = await fetch(`${API_URL}/runs/${runId}/receipt`);
  if (!response.ok) {
    throw new Error(`Failed to fetch receipt: ${response.statusText}`);
  }
  return response.json();
}
