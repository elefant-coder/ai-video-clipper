"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Download, Clock, AlertCircle, CheckCircle2, Loader2 } from "lucide-react";
import { getJob, getClipDownloadUrl, getStatusLabel, type Job } from "@/lib/api";
import { cn } from "@/lib/utils";

export default function JobPage() {
  const params = useParams();
  const jobId = params.job_id as string;
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!jobId) return;

    const fetchJob = async () => {
      try {
        const data = await getJob(jobId);
        setJob(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "エラーが発生しました");
      }
    };

    fetchJob();

    // ポーリング: 完了/失敗するまで2秒ごとに更新
    const interval = setInterval(async () => {
      try {
        const data = await getJob(jobId);
        setJob(data);
        if (data.status === "completed" || data.status === "failed") {
          clearInterval(interval);
        }
      } catch {
        // ignore
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [jobId]);

  if (error) {
    return (
      <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-6 text-center space-y-4">
        <AlertCircle className="h-12 w-12 text-red-500 mx-auto" />
        <h2 className="text-lg font-semibold text-red-500">エラー</h2>
        <p className="text-muted-foreground">{error}</p>
      </div>
    );
  }

  if (!job) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  const isProcessing = job.status === "processing";
  const isCompleted = job.status === "completed";
  const isFailed = job.status === "failed";

  return (
    <div className="space-y-8">
      {/* Status Card */}
      <div className="rounded-xl border border-border bg-card p-6 space-y-4">
        <div className="flex items-center gap-3">
          {isFailed ? (
            <AlertCircle className="h-6 w-6 text-red-500" />
          ) : isCompleted ? (
            <CheckCircle2 className="h-6 w-6 text-green-500" />
          ) : (
            <Loader2 className="h-6 w-6 animate-spin text-primary" />
          )}
          <h2
            className={cn(
              "text-lg font-semibold",
              isFailed && "text-red-500",
              isCompleted && "text-green-500"
            )}
          >
            {getStatusLabel(job.status, job.progress)}
          </h2>
        </div>

        {isFailed && job.error && (
          <div className="rounded-lg bg-red-500/10 p-4">
            <p className="text-sm text-red-500">{job.error}</p>
          </div>
        )}

        {isProcessing && (
          <p className="text-sm text-muted-foreground">{job.progress}</p>
        )}
      </div>

      {/* Clips */}
      {isCompleted && job.clips.length > 0 && (
        <div className="space-y-4">
          <h2 className="text-xl font-bold">生成された切り抜き ({job.clips.length}件)</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            {job.clips.map((clip, index) => (
              <ClipCard
                key={index}
                clip={clip}
                index={index}
                jobId={jobId}
              />
            ))}
          </div>
        </div>
      )}

      {isCompleted && job.clips.length === 0 && (
        <div className="text-center py-8 text-muted-foreground">
          切り抜き候補が見つかりませんでした
        </div>
      )}
    </div>
  );
}

function ClipCard({
  clip,
  index,
  jobId,
}: {
  clip: Job["clips"][number];
  index: number;
  jobId: string;
}) {
  const duration = clip.end - clip.start;
  const formatTime = (s: number) => {
    const m = Math.floor(s / 60);
    const sec = Math.floor(s % 60);
    return `${m}:${sec.toString().padStart(2, "0")}`;
  };

  return (
    <div className="rounded-xl border border-border bg-card overflow-hidden">
      <div className="aspect-[9/16] bg-secondary flex items-center justify-center">
        <video
          src={getClipDownloadUrl(jobId, index)}
          controls
          className="w-full h-full object-cover"
        />
      </div>
      <div className="p-4 space-y-3">
        <h3 className="font-semibold">{clip.title}</h3>
        <p className="text-sm text-muted-foreground">{clip.reason}</p>
        <div className="flex items-center justify-between">
          <span className="text-xs text-muted-foreground flex items-center gap-1">
            <Clock className="h-3 w-3" />
            {formatTime(clip.start)} - {formatTime(clip.end)} ({Math.round(duration)}秒)
          </span>
          <a
            href={getClipDownloadUrl(jobId, index)}
            download={`clip_${index + 1}.mp4`}
            className="flex items-center gap-1 text-sm text-primary hover:underline"
          >
            <Download className="h-4 w-4" />
            ダウンロード
          </a>
        </div>
      </div>
    </div>
  );
}
