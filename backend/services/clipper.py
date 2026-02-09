import subprocess
from pathlib import Path


def create_clip(
    video_path: Path,
    start: float,
    end: float,
    output_path: Path,
    vertical: bool = True,
) -> Path:
    """動画から指定区間を切り出す。vertical=Trueなら9:16にクロップする。"""
    duration = end - start

    filter_parts: list[str] = []
    if vertical:
        # 中央を基準に9:16にクロップ
        filter_parts.append(
            "crop=ih*9/16:ih:(iw-ih*9/16)/2:0"
        )
        filter_parts.append("scale=1080:1920")

    filter_str = ",".join(filter_parts) if filter_parts else None

    cmd = [
        "ffmpeg",
        "-ss",
        str(start),
        "-i",
        str(video_path),
        "-t",
        str(duration),
    ]

    if filter_str:
        cmd.extend(["-vf", filter_str])

    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-c:a",
            "aac",
            "-preset",
            "fast",
            "-y",
            str(output_path),
        ]
    )

    subprocess.run(cmd, check=True, capture_output=True)
    return output_path


def create_clips(
    video_path: Path,
    highlights: list[dict],
    output_dir: Path,
    vertical: bool = True,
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
        )
        results.append(
            {
                "file": str(output_path),
                "title": highlight.get("title", f"Clip {i + 1}"),
                "reason": highlight.get("reason", ""),
                "start": highlight["start"],
                "end": highlight["end"],
            }
        )

    return results
