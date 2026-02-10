const API_BASE = "/api";

export interface Job {
  job_id: string;
  status: "processing" | "completed" | "failed";
  progress: string;
  percent: number;
  clips: Clip[];
  error?: string | null;
}

export interface Clip {
  file: string;
  title: string;
  reason: string;
  start: number;
  end: number;
}

export function getStatusLabel(status: Job["status"], progress: string): string {
  if (status === "failed") return "エラーが発生しました";
  if (status === "completed") return "完了！";
  return progress || "処理中...";
}

export async function createJob(youtubeUrl: string): Promise<{ job_id: string }> {
  const res = await fetch(`${API_BASE}/process`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url: youtubeUrl }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail ?? "ジョブの作成に失敗しました");
  }
  return res.json();
}

export async function getJob(jobId: string): Promise<Job> {
  const res = await fetch(`${API_BASE}/status/${jobId}`);
  if (!res.ok) {
    throw new Error("ジョブ情報の取得に失敗しました");
  }
  return res.json();
}

export function getClipDownloadUrl(jobId: string, clipIndex: number): string {
  return `${API_BASE}/clips/${jobId}/${clipIndex}`;
}
