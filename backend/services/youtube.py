import subprocess
import tempfile
from pathlib import Path

import yt_dlp


def download_video(url: str, output_dir: Path) -> Path:
    """YouTube動画をダウンロードし、動画ファイルのパスを返す。"""
    output_template = str(output_dir / "%(id)s.%(ext)s")
    ydl_opts = {
        "format": "bv*+ba/b",
        "outtmpl": output_template,
        "quiet": True,
        "no_warnings": True,
        "merge_output_format": "mp4",
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        video_id = info["id"]

    video_path = output_dir / f"{video_id}.mp4"
    if not video_path.exists() or video_path.stat().st_size == 0:
        raise RuntimeError(f"ダウンロードに失敗しました: {video_path}")

    return video_path


def extract_audio(video_path: Path, output_dir: Path) -> Path:
    """動画から音声を抽出してWAVファイルとして保存する。"""
    audio_path = output_dir / f"{video_path.stem}.wav"
    cmd = [
        "ffmpeg",
        "-i",
        str(video_path),
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ar",
        "16000",
        "-ac",
        "1",
        "-y",
        str(audio_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return audio_path


def split_audio(audio_path: Path, max_size_mb: int = 24) -> list[Path]:
    """音声ファイルを指定サイズ以下に分割する（Groq 25MB制限対応）。"""
    file_size_mb = audio_path.stat().st_size / (1024 * 1024)

    if file_size_mb <= max_size_mb:
        return [audio_path]

    # 音声の長さを取得
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    total_duration = float(result.stdout.strip())

    # 分割数を計算
    num_chunks = int(file_size_mb / max_size_mb) + 1
    chunk_duration = total_duration / num_chunks

    chunks: list[Path] = []
    for i in range(num_chunks):
        start = i * chunk_duration
        chunk_path = audio_path.parent / f"{audio_path.stem}_chunk{i:03d}.wav"
        cmd = [
            "ffmpeg",
            "-i",
            str(audio_path),
            "-ss",
            str(start),
            "-t",
            str(chunk_duration),
            "-acodec",
            "pcm_s16le",
            "-ar",
            "16000",
            "-ac",
            "1",
            "-y",
            str(chunk_path),
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        chunks.append(chunk_path)

    return chunks
