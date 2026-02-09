"use client";

import { useState, useRef } from "react";
import { Download, Play, Pause, Clock } from "lucide-react";
import type { Clip } from "@/lib/api";
import { getClipDownloadUrl } from "@/lib/api";
import { cn } from "@/lib/utils";

interface ClipCardProps {
  clip: Clip;
  index: number;
  jobId: string;
}

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

export function ClipCard({ clip, index, jobId }: ClipCardProps) {
  const [playing, setPlaying] = useState(false);
  const videoRef = useRef<HTMLVideoElement>(null);
  const duration = clip.end - clip.start;
  const downloadUrl = getClipDownloadUrl(jobId, index);

  const togglePlay = () => {
    const video = videoRef.current;
    if (!video) return;

    if (playing) {
      video.pause();
    } else {
      video.play();
    }
  };

  return (
    <div className="overflow-hidden rounded-xl border border-border bg-card transition-colors hover:border-primary/50">
      {/* Video Preview */}
      <div className="relative aspect-video bg-black">
        <video
          ref={videoRef}
          src={downloadUrl}
          className="h-full w-full object-contain"
          onEnded={() => setPlaying(false)}
          onPause={() => setPlaying(false)}
          onPlay={() => setPlaying(true)}
          preload="metadata"
        />
        <button
          onClick={togglePlay}
          className={cn(
            "absolute inset-0 flex items-center justify-center",
            "bg-black/30 opacity-0 hover:opacity-100 transition-opacity",
            !playing && "opacity-100"
          )}
        >
          <div className="flex h-14 w-14 items-center justify-center rounded-full bg-primary/90 text-primary-foreground">
            {playing ? (
              <Pause className="h-6 w-6" />
            ) : (
              <Play className="h-6 w-6 ml-1" />
            )}
          </div>
        </button>
      </div>

      {/* Info */}
      <div className="p-4 space-y-3">
        <div className="space-y-1">
          <h3 className="font-semibold leading-tight">
            <span className="text-primary mr-1.5">#{index + 1}</span>
            {clip.title}
          </h3>
          <p className="text-sm text-muted-foreground">{clip.reason}</p>
        </div>

        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
            <Clock className="h-3.5 w-3.5" />
            <span>
              {formatTime(clip.start)} - {formatTime(clip.end)}
              （{Math.round(duration)}秒）
            </span>
          </div>

          <a
            href={downloadUrl}
            download
            className={cn(
              "flex items-center gap-1.5 rounded-lg px-3 py-1.5",
              "bg-primary text-primary-foreground text-sm font-medium",
              "hover:bg-primary/90 transition-colors"
            )}
          >
            <Download className="h-4 w-4" />
            保存
          </a>
        </div>
      </div>
    </div>
  );
}
