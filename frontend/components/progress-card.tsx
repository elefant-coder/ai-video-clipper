"use client";

import { AlertCircle, CheckCircle2, Loader2 } from "lucide-react";
import type { Job } from "@/lib/api";
import { getStatusLabel } from "@/lib/api";
import { cn } from "@/lib/utils";

interface ProgressCardProps {
  job: Job;
}

export function ProgressCard({ job }: ProgressCardProps) {
  const isError = job.status === "failed";
  const isDone = job.status === "completed";
  const isProcessing = job.status === "processing";

  return (
    <div className="rounded-xl border border-border bg-card p-6 space-y-6">
      {/* Status Header */}
      <div className="flex items-center gap-3">
        {isError ? (
          <AlertCircle className="h-6 w-6 text-red-500" />
        ) : isDone ? (
          <CheckCircle2 className="h-6 w-6 text-green-500" />
        ) : (
          <Loader2 className="h-6 w-6 animate-spin text-primary" />
        )}
        <h2
          className={cn(
            "text-lg font-semibold",
            isError && "text-red-500",
            isDone && "text-green-500"
          )}
        >
          {getStatusLabel(job.status, job.progress)}
        </h2>
      </div>

      {/* Progress Bar */}
      {isProcessing && (
        <div className="space-y-2">
          <div className="flex items-center justify-between text-sm">
            <span className="text-muted-foreground">{job.progress}</span>
            <span className="font-medium">{job.percent}%</span>
          </div>
          <div className="h-2 w-full rounded-full bg-secondary">
            <div
              className="h-full rounded-full bg-primary transition-all duration-500 ease-out"
              style={{ width: `${job.percent}%` }}
            />
          </div>
        </div>
      )}

      {/* Error Message */}
      {isError && job.error && (
        <div className="rounded-lg bg-red-500/10 p-4">
          <p className="text-sm text-red-500">{job.error}</p>
        </div>
      )}
    </div>
  );
}
