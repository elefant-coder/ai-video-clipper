"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Scissors, Loader2 } from "lucide-react";
import { createJob } from "@/lib/api";
import { cn } from "@/lib/utils";

export function UrlInput() {
  const router = useRouter();
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const isValid = (value: string): boolean => {
    const trimmed = value.trim();
    // YouTube URL or local file path
    return (
      /^https?:\/\/(www\.)?(youtube\.com\/watch\?v=|youtu\.be\/)[\w-]+/.test(trimmed) ||
      trimmed.startsWith("/")
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    if (!url.trim()) {
      setError("URLまたはファイルパスを入力してください");
      return;
    }
    if (!isValid(url)) {
      setError("YouTube URLまたはローカルファイルパスを入力してください");
      return;
    }

    setLoading(true);
    try {
      const { job_id } = await createJob(url);
      router.push(`/jobs/${job_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "エラーが発生しました");
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="w-full space-y-4">
      <div className="relative">
        <input
          type="text"
          value={url}
          onChange={(e) => {
            setUrl(e.target.value);
            setError("");
          }}
          placeholder="YouTube URL or /path/to/video.mp4"
          disabled={loading}
          className={cn(
            "w-full rounded-xl border bg-card px-4 py-4 text-base text-card-foreground",
            "placeholder:text-muted-foreground",
            "focus:outline-none focus:ring-2 focus:ring-ring",
            "disabled:opacity-50",
            error && "border-red-500 focus:ring-red-500"
          )}
        />
      </div>

      {error && <p className="text-sm text-red-500">{error}</p>}

      <button
        type="submit"
        disabled={loading}
        className={cn(
          "flex w-full items-center justify-center gap-2 rounded-xl px-6 py-4",
          "bg-primary text-primary-foreground font-semibold text-base",
          "hover:bg-primary/90 transition-colors",
          "disabled:opacity-50 disabled:cursor-not-allowed"
        )}
      >
        {loading ? (
          <>
            <Loader2 className="h-5 w-5 animate-spin" />
            処理を開始しています...
          </>
        ) : (
          <>
            <Scissors className="h-5 w-5" />
            切り抜きを生成
          </>
        )}
      </button>
    </form>
  );
}
