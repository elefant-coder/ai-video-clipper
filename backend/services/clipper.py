"""動画切り抜き生成モジュール。

Pillow で生成したオーバーレイ PNG を ffmpeg の overlay フィルターで
合成することで、drawtext / subtitles フィルターが無い ffmpeg でも
日本語タイトル・字幕を表示する。
"""

import logging
import shutil
import subprocess
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)

MAX_CLIP_SECONDS = 90

from services.overlay import (
    CANVAS_H,
    CANVAS_W,
    create_subtitle_image,
    create_title_image,
)

# ---------------------------------------------------------------------------
# SRT 関連
# ---------------------------------------------------------------------------


def create_srt_file(
    segments: list[dict], start_offset: float, output_path: Path
) -> Path:
    """セグメントからSRTファイルを生成する。"""
    with open(output_path, "w", encoding="utf-8") as f:
        idx = 1
        for seg in segments:
            seg_start = seg["start"] - start_offset
            seg_end = seg["end"] - start_offset
            if seg_start < 0:
                seg_start = 0
            if seg_end < 0:
                continue

            start_str = _format_srt_time(seg_start)
            end_str = _format_srt_time(seg_end)
            text = seg["text"].strip()

            f.write(f"{idx}\n")
            f.write(f"{start_str} --> {end_str}\n")
            f.write(f"{text}\n\n")
            idx += 1

    return output_path


def _format_srt_time(seconds: float) -> str:
    """秒数をSRT形式（HH:MM:SS,mmm）に変換。"""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


# ---------------------------------------------------------------------------
# ffmpeg 実行
# ---------------------------------------------------------------------------


def _run_ffmpeg_simple(
    video_path: Path,
    start: float,
    duration: float,
    output_path: Path,
    vf: str,
) -> None:
    """シンプルな -vf で ffmpeg を実行する（フォールバック用）。"""
    cmd = [
        "ffmpeg",
        "-ss", str(start),
        "-i", str(video_path),
        "-t", str(duration),
        "-vf", vf,
        "-c:v", "libx264",
        "-c:a", "aac",
        "-preset", "fast",
        "-y",
        str(output_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def _run_ffmpeg_overlay(
    video_path: Path,
    start: float,
    duration: float,
    output_path: Path,
    title_img: Path | None,
    subtitle_entries: list[dict] | None,
) -> None:
    """Pillow で生成した PNG を overlay で合成する ffmpeg を実行する。

    subtitle_entries: [{"path": Path, "start": float, "end": float}, ...]
    """
    cmd: list[str] = [
        "ffmpeg",
        "-ss", str(start),
        "-t", str(duration),
        "-i", str(video_path),
    ]

    # --- 追加入力 ---
    input_idx = 1  # 0 = 動画本体

    title_input: int | None = None
    if title_img:
        cmd.extend(["-i", str(title_img)])
        title_input = input_idx
        input_idx += 1

    sub_inputs: list[dict] = []
    if subtitle_entries:
        for entry in subtitle_entries:
            cmd.extend(["-i", str(entry["path"])])
            sub_inputs.append({
                "idx": input_idx,
                "start": entry["start"],
                "end": entry["end"],
            })
            input_idx += 1

    # --- filter_complex 構築 ---
    filters: list[str] = []
    # ベース: scale + 中央配置 pad
    filters.append(
        f"[0:v]scale={CANVAS_W}:-2,"
        f"pad={CANVAS_W}:{CANVAS_H}:0:(oh-ih)/2:black[bg]"
    )

    prev = "bg"

    # タイトルオーバーレイ
    if title_input is not None:
        out = "titled"
        filters.append(f"[{prev}][{title_input}:v]overlay=0:0[{out}]")
        prev = out

    # 字幕オーバーレイ（enable で時間制御）
    for i, sub in enumerate(sub_inputs):
        is_last = i == len(sub_inputs) - 1
        out = "out" if is_last else f"s{i}"
        filters.append(
            f"[{prev}][{sub['idx']}:v]overlay=0:0"
            f":enable='between(t,{sub['start']:.3f},{sub['end']:.3f})'"
            f"[{out}]"
        )
        prev = out

    # タイトルも字幕もない場合は filter_complex 不要
    if title_input is None and not sub_inputs:
        vf = (
            f"scale={CANVAS_W}:-2,"
            f"pad={CANVAS_W}:{CANVAS_H}:0:(oh-ih)/2:black"
        )
        cmd.extend(["-vf", vf])
    else:
        fc = ";".join(filters)
        cmd.extend(["-filter_complex", fc])
        cmd.extend(["-map", f"[{prev}]", "-map", "0:a?"])

    cmd.extend([
        "-c:v", "libx264",
        "-c:a", "aac",
        "-preset", "fast",
        "-y",
        str(output_path),
    ])

    subprocess.run(cmd, check=True, capture_output=True)


# ---------------------------------------------------------------------------
# クリップ生成
# ---------------------------------------------------------------------------


def create_clip(
    video_path: Path,
    start: float,
    end: float,
    output_path: Path,
    vertical: bool = True,
    title: str | None = None,
    segments: list[dict] | None = None,
) -> Path:
    """動画から指定区間を切り出す。タイトル・字幕付き。最大90秒。"""
    duration = end - start
    if duration > MAX_CLIP_SECONDS:
        logger.warning(
            "クリップが%d秒 → %d秒に強制カット (start=%.1f)",
            int(duration), MAX_CLIP_SECONDS, start,
        )
        end = start + MAX_CLIP_SECONDS
        duration = MAX_CLIP_SECONDS
    video_path = video_path.resolve()
    output_path = output_path.resolve()

    if not vertical:
        # 横型はそのまま切り出し
        _run_ffmpeg_simple(
            video_path, start, duration, output_path,
            vf="scale=-2:720",
        )
        return output_path

    # --- 縦型: Pillow でオーバーレイ生成 → ffmpeg overlay ---
    tmp_dir = Path(tempfile.mkdtemp(prefix="clip_"))

    try:
        # タイトル画像
        title_img: Path | None = None
        if title:
            title_img = tmp_dir / "title.png"
            create_title_image(title, title_img)

        # 字幕画像群
        subtitle_entries: list[dict] = []
        if segments:
            clip_segs = [
                seg for seg in segments
                if seg["end"] > start and seg["start"] < end
            ]
            for i, seg in enumerate(clip_segs):
                seg_start = max(seg["start"] - start, 0)
                seg_end = min(seg["end"] - start, duration)
                text = seg["text"].strip()
                if not text:
                    continue
                img_path = tmp_dir / f"sub_{i:03d}.png"
                create_subtitle_image(text, img_path)
                subtitle_entries.append({
                    "path": img_path,
                    "start": seg_start,
                    "end": seg_end,
                })

        # ffmpeg 実行（overlay 合成）
        try:
            _run_ffmpeg_overlay(
                video_path, start, duration, output_path,
                title_img, subtitle_entries,
            )
        except subprocess.CalledProcessError:
            # オーバーレイ失敗 → レイアウトのみでフォールバック
            vf = (
                f"scale={CANVAS_W}:-2,"
                f"pad={CANVAS_W}:{CANVAS_H}:0:(oh-ih)/2:black"
            )
            _run_ffmpeg_simple(
                video_path, start, duration, output_path, vf=vf,
            )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    return output_path


def create_clips(
    video_path: Path,
    highlights: list[dict],
    output_dir: Path,
    vertical: bool = True,
    segments: list[dict] | None = None,
) -> list[dict]:
    """複数のハイライト区間から切り抜きを一括生成する。"""
    output_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []

    for i, highlight in enumerate(highlights):
        output_path = output_dir / f"clip_{i:02d}.mp4"
        create_clip(
            video_path=video_path,
            start=highlight["start"],
            end=highlight["end"],
            output_path=output_path,
            vertical=vertical,
            title=highlight.get("title"),
            segments=segments,
        )
        results.append({
            "file": str(output_path),
            "title": highlight.get("title", f"Clip {i + 1}"),
            "reason": highlight.get("reason", ""),
            "start": highlight["start"],
            "end": highlight["end"],
        })

    return results
