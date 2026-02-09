from pathlib import Path

import httpx


def transcribe_audio(audio_path: Path, api_key: str) -> dict:
    """Groq Whisper APIで音声を文字起こしする。タイムスタンプ付きセグメントを返す。"""
    url = "https://api.groq.com/openai/v1/audio/transcriptions"
    headers = {"Authorization": f"Bearer {api_key}"}

    with open(audio_path, "rb") as f:
        files = {"file": (audio_path.name, f, "audio/wav")}
        data = {
            "model": "whisper-large-v3",
            "response_format": "verbose_json",
            "language": "ja",
            "timestamp_granularities[]": "segment",
        }
        response = httpx.post(
            url,
            headers=headers,
            files=files,
            data=data,
            timeout=300.0,
        )
        response.raise_for_status()

    return response.json()


def transcribe_chunks(
    chunks: list[Path], api_key: str
) -> list[dict]:
    """分割された音声ファイル群を順番に文字起こしし、タイムスタンプを補正して結合する。"""
    all_segments: list[dict] = []
    time_offset = 0.0

    for chunk_path in chunks:
        result = transcribe_audio(chunk_path, api_key)
        segments = result.get("segments", [])

        for seg in segments:
            all_segments.append(
                {
                    "start": seg["start"] + time_offset,
                    "end": seg["end"] + time_offset,
                    "text": seg["text"],
                }
            )

        # 次のチャンクのオフセットを計算
        if segments:
            time_offset += segments[-1]["end"]

    return all_segments
