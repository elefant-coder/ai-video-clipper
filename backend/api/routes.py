import shutil
import tempfile
import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from backend.services.clipper import create_clips
from backend.services.highlight import detect_highlights
from backend.services.transcription import transcribe_chunks
from backend.services.youtube import download_video, extract_audio, split_audio

router = APIRouter()

# ジョブの状態管理（MVP: インメモリ）
jobs: dict[str, dict] = {}

# 出力ディレクトリ
OUTPUT_BASE = Path(tempfile.gettempdir()) / "ai_video_clipper"
OUTPUT_BASE.mkdir(parents=True, exist_ok=True)


class ProcessRequest(BaseModel):
    url: str
    max_clips: int = 5
    vertical: bool = True


class JobStatus(BaseModel):
    job_id: str
    status: str
    progress: str
    clips: list[dict] = []
    error: str | None = None


def _get_api_keys() -> tuple[str, str]:
    import os

    groq_key = os.environ.get("GROQ_API_KEY", "")
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not groq_key:
        raise HTTPException(status_code=500, detail="GROQ_API_KEY not set")
    if not anthropic_key:
        raise HTTPException(status_code=500, detail="ANTHROPIC_API_KEY not set")
    return groq_key, anthropic_key


def _process_video(job_id: str, url: str, max_clips: int, vertical: bool) -> None:
    """バックグラウンドで動画処理を実行する。"""
    import os

    groq_key = os.environ.get("GROQ_API_KEY", "")
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY", "")

    job_dir = OUTPUT_BASE / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Step 1: 動画ダウンロード
        jobs[job_id]["progress"] = "動画をダウンロード中..."
        video_path = download_video(url, job_dir)

        # Step 2: 音声抽出
        jobs[job_id]["progress"] = "音声を抽出中..."
        audio_path = extract_audio(video_path, job_dir)

        # Step 3: 音声分割（25MB制限対応）
        jobs[job_id]["progress"] = "音声を分割中..."
        chunks = split_audio(audio_path)

        # Step 4: 文字起こし
        jobs[job_id]["progress"] = "文字起こし中..."
        segments = transcribe_chunks(chunks, groq_key)

        # Step 5: ハイライト検出
        jobs[job_id]["progress"] = "ハイライトを検出中..."
        highlights = detect_highlights(segments, anthropic_key, max_clips)

        # Step 6: 切り抜き生成
        jobs[job_id]["progress"] = "切り抜きを生成中..."
        clips_dir = job_dir / "clips"
        clips = create_clips(video_path, highlights, clips_dir, vertical)

        jobs[job_id]["status"] = "completed"
        jobs[job_id]["progress"] = "完了"
        jobs[job_id]["clips"] = clips

    except Exception as e:
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["progress"] = "エラーが発生しました"
        jobs[job_id]["error"] = str(e)


@router.post("/process", response_model=JobStatus)
async def process_video(
    request: ProcessRequest, background_tasks: BackgroundTasks
) -> JobStatus:
    """YouTube URLを受け取り、バックグラウンドで切り抜き処理を開始する。"""
    # APIキーの存在チェック
    _get_api_keys()

    job_id = str(uuid.uuid4())[:8]
    jobs[job_id] = {
        "status": "processing",
        "progress": "ジョブを開始しています...",
        "clips": [],
        "error": None,
    }

    background_tasks.add_task(
        _process_video, job_id, request.url, request.max_clips, request.vertical
    )

    return JobStatus(
        job_id=job_id,
        status="processing",
        progress="ジョブを開始しています...",
    )


@router.get("/status/{job_id}", response_model=JobStatus)
async def get_status(job_id: str) -> JobStatus:
    """ジョブの処理状況を取得する。"""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = jobs[job_id]
    return JobStatus(
        job_id=job_id,
        status=job["status"],
        progress=job["progress"],
        clips=job["clips"],
        error=job["error"],
    )


@router.get("/clips/{job_id}/{clip_index}")
async def download_clip(job_id: str, clip_index: int) -> FileResponse:
    """生成された切り抜きファイルをダウンロードする。"""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = jobs[job_id]
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Job not completed yet")

    if clip_index < 0 or clip_index >= len(job["clips"]):
        raise HTTPException(status_code=404, detail="Clip not found")

    clip_path = Path(job["clips"][clip_index]["file"])
    if not clip_path.exists():
        raise HTTPException(status_code=404, detail="Clip file not found")

    return FileResponse(
        path=str(clip_path),
        media_type="video/mp4",
        filename=f"clip_{clip_index:02d}.mp4",
    )


@router.delete("/jobs/{job_id}")
async def delete_job(job_id: str) -> dict:
    """ジョブとその生成ファイルを削除する。"""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    # ファイル削除
    job_dir = OUTPUT_BASE / job_id
    if job_dir.exists():
        shutil.rmtree(job_dir)

    del jobs[job_id]
    return {"message": "Job deleted"}
